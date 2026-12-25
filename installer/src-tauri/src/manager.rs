use crate::payload::{fingerprint, is_link, unpack, Payload, TARGET, VERSION};
use crate::store::{check_directory, Changes, CopyInfo, Inventory, Store, AGENTS};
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
    can_rollback: bool,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Status {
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
            agents.push(Agent {
                id,
                name,
                path: self.store.home.join(dir).join("skills/persona-swarm"),
                detected: has_agent_files(&self.store.home, id),
                state,
                version: current.map(|c| c.version.clone()),
                python: current.map(|c| c.python.clone()),
                bundled: current.is_some_and(|c| c.runtime.is_some()),
                can_rollback: state == "managed" && data.previous.contains_key(id),
            });
        }
        let meta = self.package.as_ref().map(|p| &p.meta);
        Ok(Status {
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
        self.check_runtime(&data, copy)?;
        doctor(&copy.python, &self.store.skill(id)?, id)
    }

    fn check_runtime(&self, data: &Inventory, copy: &CopyInfo) -> Result<()> {
        if let Some(key) = &copy.runtime {
            ensure!(
                fingerprint(&self.store.runtime(key)?)? == data.runtimes[key],
                "Runtime was modified"
            );
        }
        Ok(())
    }

    pub fn change(&self, ids: &[String], action: Action) -> Result<Status> {
        ensure!(
            !ids.is_empty()
                && ids.len() <= AGENTS.len()
                && ids.iter().collect::<BTreeSet<_>>().len() == ids.len(),
            "Choose one or more distinct agents"
        );
        let _lock = self.store.lock()?;
        let mut data = self.store.inventory()?;
        for id in ids {
            let state = self
                .store
                .inspect(&data, id)
                .with_context(|| format!("Unable to change {id}"))?;
            if !matches!(action, Action::Install(_)) {
                ensure!(state == "managed", "No managed copy for {id}");
            }
            if matches!(action, Action::Rollback) {
                ensure!(data.previous.contains_key(id), "No previous copy for {id}");
            }
            for copy in [data.active.get(id), data.previous.get(id)]
                .into_iter()
                .flatten()
            {
                self.check_runtime(&data, copy)?;
            }
        }
        let mut changes = Changes::new(&self.store.root)?;
        let result = self.apply(ids, action, &mut data, &mut changes);
        changes.finish(result)?;
        self.status()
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
            ensure!(&fingerprint(&installed)? == hash, "Runtime was modified");
        } else {
            let staged = changes.work("python");
            unpack(package.python, &staged, meta.python_bytes)?;
            data.runtimes.insert(key.clone(), fingerprint(&staged)?);
            changes.relocate(&staged, &installed)?;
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
                ensure!(
                    !path.starts_with(&self.store.root),
                    "Choose an independently managed Python"
                );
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
                doctor(&python, &path, id)?;
                prepared.insert(
                    id,
                    CopyInfo {
                        python: python.clone(),
                        runtime: runtime.clone(),
                        version: VERSION.into(),
                        hash: fingerprint(&path)?,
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
                doctor(&before.python, &previous, id)?;
                let temporary = changes.work(id);
                changes.relocate(&path, &temporary)?;
                changes.relocate(&previous, &path)?;
                changes.relocate(&temporary, &previous)?;
                let old = data
                    .active
                    .insert(id.clone(), before)
                    .context("Missing active copy")?;
                data.previous.insert(id.clone(), old);
                continue;
            }
            if data.previous.remove(id).is_some() {
                changes.relocate(&previous, &changes.work(&format!("older-{id}")))?;
            }
            if let Some(old) = data.active.remove(id) {
                if matches!(action, Action::Uninstall) {
                    changes.relocate(&path, &changes.work(&format!("old-{id}")))?;
                } else {
                    changes.relocate(&path, &previous)?;
                    data.previous.insert(id.clone(), old);
                }
            }
            if let Some(new) = prepared.remove(id) {
                changes.relocate(&changes.work(id), &path)?;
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
            ensure!(
                fingerprint(&path)? == data.runtimes[&key],
                "Modified runtime preserved"
            );
            changes.relocate(&path, &changes.work(&format!("old-{key}")))?;
            data.runtimes.remove(&key);
        }
        self.store.save(data)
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
    Ok(serde_json::to_string_pretty(&value)?)
}

fn python_report(python: &Path, skill: &Path, id: &str) -> Result<(bool, serde_json::Value)> {
    let name = python
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("")
        .to_ascii_lowercase();
    ensure!(
        python.is_absolute() && python.is_file() && name.starts_with("python"),
        "Choose an absolute path to a trusted Python executable"
    );
    #[cfg(windows)]
    ensure!(
        python
            .extension()
            .is_some_and(|s| s.eq_ignore_ascii_case("exe")),
        "Select python.exe"
    );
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
