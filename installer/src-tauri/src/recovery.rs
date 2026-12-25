//! Log each directory rename before it happens. The atomic inventory
//! replacement is the commit point. Recovery runs under manager.lock.
use crate::payload::fingerprint;
use crate::store::{check_directory, exists, Inventory, Store, AGENTS};
use anyhow::{bail, ensure, Context, Result};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fs::{self, File};
use std::io::ErrorKind;
use std::path::{Path, PathBuf};
use tempfile::NamedTempFile;

const PENDING: &str = "pending.json";

#[derive(Debug)]
pub struct RecoveryRequired;
impl std::fmt::Display for RecoveryRequired {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "Automatic recovery paused. Preserve the inventory, journal, staging folders and installed copies.")
    }
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Movement {
    from: PathBuf,
    to: PathBuf,
    hash: String,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Journal {
    stage: PathBuf,
    before: Inventory,
    after: Option<Inventory>,
    moves: Vec<Movement>,
}

fn sync_parent(path: &Path) -> Result<()> {
    #[cfg(unix)]
    File::open(path.parent().context("Missing parent")?)?.sync_all()?;
    #[cfg(not(unix))]
    let _ = path;
    Ok(())
}

impl Journal {
    fn write(&self, store: &Store) -> Result<()> {
        let mut out = NamedTempFile::new_in(&store.root)?;
        serde_json::to_writer(&mut out, self)?;
        out.as_file().sync_all()?;
        let path = store.root.join(PENDING);
        out.persist(&path)?;
        sync_parent(&path)
    }

    // Accept only the exact pairs used by Manager, never arbitrary saved paths.
    fn allowed(&self, store: &Store, m: &Movement) -> Result<bool> {
        for (id, _, folder) in AGENTS {
            let previous = store.previous(id);
            let staged = self.stage.join(id);
            if (m.from == previous && m.to == self.stage.join(format!("older-{id}")))
                || (m.from == staged && m.to == previous)
            {
                return Ok(true);
            }
            let live = store.home.join(folder).join("skills/persona-swarm");
            if m.from == live || m.to == live {
                store.skill(id)?;
                return Ok((m.from == live
                    && (m.to == previous
                        || m.to == staged
                        || m.to == self.stage.join(format!("old-{id}"))))
                    || (m.to == live && (m.from == previous || m.from == staged)));
            }
        }
        if m.from == self.stage.join("python") {
            return Ok(m
                .to
                .file_name()
                .and_then(|k| k.to_str())
                .is_some_and(|k| store.runtime(k).is_ok_and(|p| p == m.to)));
        }
        if let Some(key) = m.from.file_name().and_then(|n| n.to_str()) {
            if self.before.runtimes.contains_key(key) && m.from == store.runtime(key)? {
                return Ok(m.to == self.stage.join(format!("old-{key}")));
            }
        }
        Ok(false)
    }

    fn validate(&self, store: &Store) -> Result<()> {
        let suffix = self
            .stage
            .file_name()
            .and_then(|s| s.to_str())
            .and_then(|s| s.strip_prefix("install-"))
            .unwrap_or("");
        ensure!(
            self.stage.parent() == Some(store.root.as_path())
                && suffix.len() == 6
                && suffix.bytes().all(|b| b.is_ascii_alphanumeric()),
            "Invalid recovery folder"
        );
        check_directory(&self.stage)?;
        ensure!(
            self.stage.is_dir() && self.moves.len() <= 32,
            "Incomplete recovery journal"
        );
        for m in &self.moves {
            ensure!(self.allowed(store, m)?, "Unrecognized recovery operation");
        }
        Ok(())
    }

    // Check the complete affected set before moving even one directory.
    // In particular, an edited backup must not displace a healthy active copy.
    fn preflight(&self, committed: bool) -> Result<()> {
        let mut expected = BTreeMap::new();
        for (index, m) in self.moves.iter().enumerate() {
            let pending = !committed && index + 1 == self.moves.len() && exists(&m.from)?;
            expected.insert(&m.from, pending.then_some(&m.hash));
            expected.insert(&m.to, (!pending).then_some(&m.hash));
        }
        for (path, hash) in expected {
            let present = exists(path)?;
            let valid = match hash {
                Some(hash) => present && path.is_dir() && fingerprint(path)? == *hash,
                None => !present,
            };
            ensure!(valid, "Unexpected files at {}", path.display());
        }
        Ok(())
    }

    fn begin_rollback(&mut self, store: &Store) -> Result<()> {
        // A reinstall can have identical before/after inventories. Persist the
        // decision to undo before the first reverse move or log truncation.
        if self.after.take().is_some() {
            self.write(store)?;
        }
        Ok(())
    }

    fn rollback(&mut self, store: &Store) -> Result<()> {
        self.begin_rollback(store)?;
        while let Some(m) = self.moves.last() {
            // The process may have stopped between recording and renaming,
            // or between undoing this exact move and shortening the log.
            match (exists(&m.from)?, exists(&m.to)?) {
                (true, false) if m.from.is_dir() && fingerprint(&m.from)? == m.hash => (),
                (false, true) if m.to.is_dir() && fingerprint(&m.to)? == m.hash => {
                    fs::rename(&m.to, &m.from)?;
                    sync_parent(&m.from)?;
                    sync_parent(&m.to)?;
                }
                _ => bail!(
                    "Unexpected files. Check both locations: {} and {}",
                    m.from.display(),
                    m.to.display()
                ),
            }
            self.moves.pop();
            self.write(store)?;
        }
        Ok(())
    }
}

pub fn recover(store: &Store) -> Result<bool> {
    let path = store.root.join(PENDING);
    if !exists(&path)? {
        return recover_legacy(store);
    }
    ensure!(
        path.is_file() && path.metadata()?.len() <= 1024 * 1024,
        "Invalid recovery journal"
    );
    let mut journal: Journal = serde_json::from_reader(File::open(&path)?)?;
    let inventory = store.inventory()?;
    journal.validate(store)?;
    let committed = journal.after.as_ref() == Some(&inventory);
    journal.finish(store, committed)?;
    Ok(true)
}

fn remove_verified(dir: &Path, hash: &str) {
    if dir.is_dir() && fingerprint(dir).is_ok_and(|actual| actual == hash) {
        let _ = fs::remove_dir_all(dir);
    }
}

impl Journal {
    // Use the same checks during ordinary completion and on the next launch.
    fn finish(&mut self, store: &Store, committed: bool) -> Result<()> {
        self.preflight(committed)?;
        let cleanup: Vec<_> = self
            .moves
            .iter()
            .filter_map(|m| {
                let file = if committed { &m.to } else { &m.from };
                (file.parent() == Some(self.stage.as_path()))
                    .then(|| (file.clone(), m.hash.clone()))
            })
            .collect();
        if !committed {
            ensure!(
                store.inventory()? == self.before,
                "Inventory changed during recovery"
            );
            self.rollback(store)?;
        }
        let path = store.root.join(PENDING);
        sync_parent(&path)?;
        fs::remove_file(&path)?;
        sync_parent(&path)?;
        // Unknown or changed files stay on disk, even after a successful commit.
        for (dir, hash) in cleanup {
            remove_verified(&dir, &hash);
        }
        let _ = fs::remove_dir(&self.stage);
        Ok(())
    }
}

// dev.3 had no journal. Restore only an exact, unclaimed backup of the
// inventory's sole active copy, and never replace an existing destination.
fn recover_legacy(store: &Store) -> Result<bool> {
    let data = store.inventory()?;
    let mut restored = false;
    for (id, copy) in &data.active {
        let backup = store.previous(id);
        if data.previous.contains_key(id) || !backup.is_dir() {
            continue;
        }
        let Ok(live) = store.skill(id) else {
            continue;
        };
        if !matches!(exists(&live), Ok(false))
            || !fingerprint(&backup).is_ok_and(|h| h == copy.hash)
        {
            continue;
        }
        fs::create_dir_all(live.parent().context("Missing skill folder")?)?;
        fs::rename(&backup, &live)?;
        restored = true;
    }
    Ok(restored)
}

pub struct Changes<'a> {
    store: &'a Store,
    journal: Journal,
    prepared: BTreeMap<PathBuf, String>,
}

impl<'a> Changes<'a> {
    pub fn new(store: &'a Store) -> Result<Self> {
        ensure!(
            !exists(&store.root.join(PENDING))?,
            "Recovery is still pending"
        );
        let before = store.inventory()?;
        // A panic must not drop a staging folder containing a user's old copy.
        let stage = tempfile::Builder::new()
            .prefix("install-")
            .rand_bytes(6)
            .tempdir_in(&store.root)?
            .keep();
        Ok(Self {
            store,
            prepared: BTreeMap::new(),
            journal: Journal {
                stage,
                before,
                after: None,
                moves: vec![],
            },
        })
    }

    pub fn work(&self, leaf: &str) -> PathBuf {
        self.journal.stage.join(leaf)
    }
    pub fn prepared_skill(&mut self, id: &str) -> Result<String> {
        let path = self.work(id);
        let hash = fingerprint(&path)?;
        self.prepared.insert(path, hash.clone());
        Ok(hash)
    }

    #[cfg(test)]
    pub fn relocate(&mut self, from: &Path, to: &Path) -> Result<()> {
        self.relocate_checked(from, to, &fingerprint(from)?)
    }

    pub fn relocate_checked(&mut self, from: &Path, to: &Path, expected: &str) -> Result<()> {
        ensure!(
            exists(from)? && from.is_dir() && !exists(to)?,
            "Unable to swap {} and {}",
            from.display(),
            to.display()
        );
        fs::create_dir_all(to.parent().context("Invalid destination")?)?;
        ensure!(
            fingerprint(from)? == expected,
            "Installation changed before moving {}",
            from.display()
        );
        self.journal.moves.push(Movement {
            from: from.into(),
            to: to.into(),
            hash: expected.to_owned(),
        });
        self.journal.write(self.store)?;
        if let Err(err) = fs::rename(from, to) {
            if err.kind() == ErrorKind::CrossesDevices {
                bail!("Manager needs the skill and local app data on the same volume. Use the manual installation for separate volumes.");
            }
            return Err(err).with_context(|| {
                format!(
                    "Cannot move {} to {}. Check permissions and close active sessions",
                    from.display(),
                    to.display()
                )
            });
        }
        sync_parent(from)?;
        sync_parent(to)
    }

    pub fn commit(&mut self, data: &Inventory) -> Result<()> {
        self.journal.preflight(true)?;
        self.journal.after = Some(data.clone());
        self.journal.write(self.store)?;
        self.store.save(data)
    }

    pub fn finish(mut self, result: Result<()>) -> Result<()> {
        if exists(&self.store.root.join(PENDING))? {
            self.journal
                .finish(self.store, result.is_ok())
                .context(RecoveryRequired)?;
        }
        // A diagnostic may fail before the first rename.
        for (path, hash) in &self.prepared {
            remove_verified(path, hash);
        }
        let _ = fs::remove_dir(&self.journal.stage);
        result
    }
}

#[cfg(test)]
mod tests;
