mod backup;
mod python_path;

pub use backup::{Backup, BackupUnavailable};
pub use python_path::LauncherMismatch;

use crate::payload::{
    fingerprint, is_link, isolate_bytecode, matches_installation, unpack, Payload, TARGET, VERSION,
};
use crate::recovery::Changes;
use crate::store::{check_directory, CopyInfo, Inventory, Store, AGENTS};
use anyhow::{ensure, Context, Result};
use serde::Serialize;
use std::collections::{BTreeMap, BTreeSet};
use std::fs::File;
use std::io::{Read, Seek};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct Agent {
    id: &'static str,
    name: &'static str,
    path: PathBuf,
    detected: bool,
    state: &'static str,
    version: Option<String>,
    python: Option<PathBuf>,
    bundled: bool,
    previous: Option<Backup>,
    can_rollback: bool,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Status {
    recovered: bool,
    version: &'static str,
    platform: &'static str,
    payload_ready: bool,
    runtime_path: PathBuf,
    runtime_bytes: u64,
    skill_bytes: u64,
    agents: Vec<Agent>,
}

pub enum Action {
    Install(Option<PathBuf>),
    Uninstall,
    Rollback,
}

pub struct Manager<'a> {
    pub store: Store,
    pub package: Option<Payload<'a>>,
}

// A hint only. Manager creates the skill directories itself, so check metadata
// for host-specific files without reading configuration or running an agent.
fn has_agent_files(home: &Path, id: &str) -> bool {
    let markers: &[&str] = match id {
        "codex" => &[".codex/config.toml", ".codex/version.json"],
        "claude-code" => &[".claude.json", ".claude/settings.json"],
        "cursor" => &[
            ".cursor/cli-config.json",
            ".cursor/argv.json",
            ".cursor/mcp.json",
        ],
        _ => return false,
    };
    markers.iter().any(|marker| {
        let path = home.join(marker);
        path.parent()
            .is_some_and(|dir| check_directory(dir).is_ok())
            && path
                .symlink_metadata()
                .is_ok_and(|meta| meta.is_file() && !is_link(&meta))
    })
}

impl Manager<'_> {
    pub fn status(&self) -> Result<Status> {
        let guard = self
            .store
            .root
            .is_dir()
            .then(|| self.store.lock())
            .transpose()?;
        self.status_locked(guard.as_ref().is_some_and(|g| g.recovered))
    }

    fn status_locked(&self, recovered: bool) -> Result<Status> {
        let data = self.store.inventory()?;
        let mut agents = Vec::new();
        let mut runtime_ok = BTreeMap::new();
        for (id, name, dir) in AGENTS {
            let current = data.active.get(id);
            let mut state = self
                .store
                .inspect(&data, id)
                .unwrap_or(if current.is_some() {
                    "modified"
                } else {
                    "conflict"
                });
            for copy in [current, data.previous.get(id)].into_iter().flatten() {
                if let Some(key) = &copy.runtime {
                    if !*runtime_ok
                        .entry(key)
                        .or_insert_with(|| self.check_runtime(&data, copy).is_ok())
                    {
                        state = "modified";
                    }
                }
            }
            let previous = data.previous.get(id).map(|copy| {
                let mut backup = Backup::describe(copy, &self.store, &data);
                if let Some(key) = &copy.runtime {
                    backup.available &= runtime_ok[key];
                }
                backup
            });
            agents.push(Agent {
                id,
                name,
                path: self.store.home.join(dir).join("skills/persona-swarm"),
                detected: has_agent_files(&self.store.home, id),
                state,
                version: current.map(|c| c.version.clone()),
                python: current.map(|c| c.python.clone()),
                bundled: current.is_some_and(|c| c.runtime.is_some()),
                can_rollback: state == "managed" && previous.as_ref().is_some_and(|b| b.available),
                previous,
            });
        }
        let meta = self.package.as_ref().map(|p| &p.meta);
        Ok(Status {
            recovered,
            version: VERSION,
            platform: TARGET,
            payload_ready: meta.is_some(),
            runtime_path: self.store.root.join("runtimes"),
            runtime_bytes: meta.map_or(0, |m| m.python_bytes),
            skill_bytes: meta.map_or(0, |m| m.skill_bytes),
            agents,
        })
    }

    pub fn diagnose(&self, id: &str) -> Result<String> {
        let _lock = self.store.lock()?;
        let data = self.store.inventory()?;
        ensure!(
            self.store.inspect(&data, id)? == "managed",
            "Select a managed installation"
        );
        let copy = &data.active[id];
        self.prepare_copy(&data, copy, &self.store.skill(id)?)?;
        if copy.runtime.is_none() {
            python_path::independent(&copy.python, &self.store, &data)
                .context(PythonCheck::default())?;
        }
        doctor(&copy.python, &self.store.skill(id)?, id)
    }

    fn check_runtime(&self, data: &Inventory, copy: &CopyInfo) -> Result<()> {
        if let Some(key) = &copy.runtime {
            ensure!(
                matches_installation(&self.store.runtime(key)?, &data.runtimes[key])?,
                "Runtime was modified"
            );
        }
        Ok(())
    }

    // Status is read-only for bytecode. Before invoking Python or moving any
    // managed copy, isolate caches under the lock and verify the exact bytes.
    fn prepare_copy(&self, data: &Inventory, copy: &CopyInfo, path: &Path) -> Result<()> {
        isolate_bytecode(path, &copy.hash, &self.store.root)?;
        if let Some(key) = &copy.runtime {
            isolate_bytecode(
                &self.store.runtime(key)?,
                &data.runtimes[key],
                &self.store.root,
            )?;
        }
        Ok(())
    }

    pub fn change(&self, ids: &[String], action: Action) -> Result<Status> {
        // Tests of the internal lifecycle use the same review path as the UI.
        #[cfg(test)]
        if matches!(action, Action::Rollback) {
            let expected = self
                .status()?
                .agents
                .into_iter()
                .filter(|agent| ids.iter().any(|id| id == agent.id))
                .filter_map(|agent| agent.previous.map(|copy| (agent.id.to_owned(), copy)))
                .collect();
            return self.rollback_reviewed(ids, &expected, true);
        }
        ensure!(
            !matches!(action, Action::Rollback),
            "Review the backup before restoring"
        );
        self.change_checked(ids, action, None)
    }

    pub fn rollback_reviewed(
        &self,
        ids: &[String],
        expected: &BTreeMap<String, Backup>,
        trust: bool,
    ) -> Result<Status> {
        self.change_checked(ids, Action::Rollback, Some((expected, trust)))
    }

    fn change_checked(
        &self,
        ids: &[String],
        action: Action,
        review: Option<(&BTreeMap<String, Backup>, bool)>,
    ) -> Result<Status> {
        ensure!(
            !ids.is_empty()
                && ids.len() <= AGENTS.len()
                && ids.iter().collect::<BTreeSet<_>>().len() == ids.len(),
            "Choose one or more distinct agents"
        );
        let guard = self.store.lock()?;
        let mut data = self.store.inventory()?;
        // Compare every target under the transaction lock before running even
        // the first interpreter. No path from the review request is executed.
        if let Some((expected, trust)) = review {
            backup::check_review(&self.store, &data, ids, expected, trust)?;
        }
        for id in ids {
            let state = self
                .store
                .inspect(&data, id)
                .with_context(|| format!("Unable to change {id}"))?;
            if !matches!(action, Action::Install(_)) {
                ensure!(state == "managed", "No managed copy for {id}");
            }
            if let Some(copy) = data.active.get(id) {
                self.prepare_copy(&data, copy, &self.store.skill(id)?)?;
            }
            if let Some(copy) = data.previous.get(id) {
                let prepared = self.prepare_copy(&data, copy, &self.store.previous(id));
                if matches!(action, Action::Rollback) {
                    prepared.with_context(|| BackupUnavailable::new(id, &copy.python))?;
                } else {
                    prepared?;
                }
            }
        }
        let mut changes = Changes::new(&self.store)?;
        let result = self.apply(ids, action, &mut data, &mut changes);
        changes.finish(result)?;
        self.status_locked(guard.recovered)
    }

    fn prepare_runtime(
        &self,
        package: &Payload,
        data: &mut Inventory,
        changes: &mut Changes,
    ) -> Result<(PathBuf, String)> {
        let meta = &package.meta;
        let key = &meta.python_sha256;
        let installed = self.store.runtime(key)?;
        if let Some(hash) = data.runtimes.get(key) {
            isolate_bytecode(&installed, hash, &self.store.root)?;
        } else {
            let staged = changes.work("python");
            unpack(package.python, &staged, meta.python_bytes)?;
            data.runtimes.insert(key.clone(), fingerprint(&staged)?);
            changes.relocate_checked(&staged, &installed, &data.runtimes[key])?;
        }
        Ok((installed.join(&meta.python), key.clone()))
    }

    fn apply(
        &self,
        ids: &[String],
        action: Action,
        data: &mut Inventory,
        changes: &mut Changes,
    ) -> Result<()> {
        let mut prepared = BTreeMap::new();
        if let Action::Install(ref selected) = action {
            let package = self
                .package
                .as_ref()
                .context("Installer payload is missing")?;
            package.validate()?;
            let (python, runtime) = if let Some(path) = selected {
                python_path::independent(path, &self.store, data).context(PythonCheck::default())?;
                (path.clone(), None)
            } else {
                let (path, key) = self.prepare_runtime(package, data, changes)?;
                (path, Some(key))
            };
            for id in ids {
                let path = changes.work(id);
                unpack(package.skill, &path, package.meta.skill_bytes)?;
                let marker = serde_json::json!({
                    "version": VERSION, "agent":id, "python":python, "bundled":runtime.is_some()
                });
                serde_json::to_writer_pretty(
                    File::create_new(path.join("manager-runtime.json"))?,
                    &marker,
                )?;
                let hash = changes.prepared_skill(id)?;
                doctor(&python, &path, id)?;
                prepared.insert(
                    id,
                    CopyInfo {
                        python: python.clone(),
                        runtime: runtime.clone(),
                        version: VERSION.into(),
                        hash,
                    },
                );
            }
        }

        for id in ids {
            let path = self.store.skill(id)?;
            let previous = self.store.previous(id);
            self.store.inspect(data, id)?;
            if matches!(action, Action::Rollback) {
                let before = data.previous.remove(id).context("Backup missing")?;
                if before.runtime.is_none() {
                    python_path::independent(&before.python, &self.store, data)
                        .with_context(|| BackupUnavailable::new(id, &before.python))?;
                }
                doctor(&before.python, &previous, id)
                    .with_context(|| BackupUnavailable::new(id, &before.python))?;
                let temporary = changes.work(id);
                let current = &data.active[id].hash;
                changes.relocate_checked(&path, &temporary, current)?;
                changes.relocate_checked(&previous, &path, &before.hash)?;
                changes.relocate_checked(&temporary, &previous, current)?;
                let old = data
                    .active
                    .insert(id.clone(), before)
                    .context("Missing active copy")?;
                data.previous.insert(id.clone(), old);
                continue;
            }
            if let Some(older) = data.previous.remove(id) {
                changes.relocate_checked(
                    &previous,
                    &changes.work(&format!("older-{id}")),
                    &older.hash,
                )?;
            }
            if let Some(old) = data.active.remove(id) {
                if matches!(action, Action::Uninstall) {
                    changes.relocate_checked(
                        &path,
                        &changes.work(&format!("old-{id}")),
                        &old.hash,
                    )?;
                } else {
                    changes.relocate_checked(&path, &previous, &old.hash)?;
                    data.previous.insert(id.clone(), old);
                }
            }
            if let Some(new) = prepared.remove(id) {
                changes.relocate_checked(&changes.work(id), &path, &new.hash)?;
                data.active.insert(id.clone(), new);
            }
        }
        // Retain interpreters used by active installations and rollback copies.
        let used: BTreeSet<_> = data
            .active
            .values()
            .chain(data.previous.values())
            .filter_map(|v| v.runtime.as_ref())
            .collect();
        for key in data.runtimes.keys().cloned().collect::<Vec<_>>() {
            if used.contains(&key) {
                continue;
            }
            let path = self.store.runtime(&key)?;
            if python_path::referenced_by_alias(data, &path)? {
                continue;
            }
            isolate_bytecode(&path, &data.runtimes[&key], &self.store.root)?;
            changes.relocate_checked(
                &path,
                &changes.work(&format!("old-{key}")),
                &data.runtimes[&key],
            )?;
            data.runtimes.remove(&key);
        }
        changes.commit(data)
    }
}

// Carry package pins separately so the UI never needs to parse English diagnostic text.
#[derive(Debug, Default)]
pub(crate) struct PythonCheck(pub Vec<String>);

impl std::fmt::Display for PythonCheck {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("Python checks failed")
    }
}

fn doctor(python: &Path, skill: &Path, id: &str) -> Result<String> {
    let (success, value) = python_report(python, skill, id).context(PythonCheck::default())?;
    // Staging has no active marker. Check the actual launcher before a
    // forwarding shim can replace a working copy or prompt dependency fixes
    // in the wrong environment.
    python_path::check_reported(python, value["python"].as_str())?;
    if !success || value["ok"] != true {
        // Read pins from this copy, including when restoring an older skill.
        let pins = std::fs::read_to_string(skill.join("requirements.txt")).unwrap_or_default();
        let packages = pins
            .lines()
            .filter_map(|pin| {
                let (name, expected) = pin.split_once("==")?;
                let actual = value["packages"].get(name)?;
                (actual.as_str() != Some(expected)).then(|| pin.to_owned())
            })
            .collect();
        return Err(anyhow::anyhow!("{}", value["issues"])).context(PythonCheck(packages));
    }
    // Staged copies and backups are outside the agent directories, so they
    // report no account marker. An installed marker must agree with doctor.
    if let Some(marker) = value.get("manager") {
        ensure!(
            marker["state"] == "active" && marker["agent"] == id,
            "Python does not match the installed Manager record"
        );
    }
    Ok(serde_json::to_string_pretty(&value)?)
}

fn python_report(python: &Path, skill: &Path, id: &str) -> Result<(bool, serde_json::Value)> {
    python_path::validate(python)?;
    let scratch = tempfile::tempdir()?;
    let mut output = tempfile::tempfile()?;
    let mut command = Command::new(python);
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        command.creation_flags(0x08000000);
    }
    let mut child = command
        .current_dir(scratch.path())
        .args(["-BEs", "-X", "utf8"])
        .arg(skill.join("scripts/doctor.py"))
        .args(["--project", ".", "--runtime", id])
        .stdin(Stdio::null())
        .stdout(output.try_clone()?)
        .stderr(Stdio::null())
        .spawn()
        .with_context(|| format!("Unable to run {}", python.display()))?;
    let start = Instant::now();
    let code = loop {
        if let Some(status) = child.try_wait()? {
            break status;
        }
        if start.elapsed() > Duration::from_secs(30) {
            let _ = child.kill();
            let _ = child.wait();
            anyhow::bail!("Python diagnostic timed out");
        }
        std::thread::sleep(Duration::from_millis(50));
    };
    output.rewind()?;
    let mut text = String::new();
    output.take(65536).read_to_string(&mut text)?;
    let value: serde_json::Value =
        serde_json::from_str(&text).context("Invalid Python diagnostic response")?;
    Ok((code.success(), value))
}
