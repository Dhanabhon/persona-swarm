//! All destinations derive from fixed agent IDs. The private inventory, never a
//! marker in a product folder, identifies copies owned by this application.
use crate::payload::{fingerprint, is_link};
use anyhow::{bail, ensure, Context, Result};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fs::{self, File};
use std::io::ErrorKind;
use std::path::{Path, PathBuf};
use tempfile::{NamedTempFile, TempDir};

pub const AGENTS: [(&str, &str, &str); 3] = [
    ("codex", "Codex", ".agents"),
    ("claude-code", "Claude Code", ".claude"),
    ("cursor", "Cursor", ".cursor"),
];

#[derive(Clone, Serialize, Deserialize)]
pub struct CopyInfo {
    pub version: String,
    pub python: PathBuf,
    pub runtime: Option<String>,
    pub hash: String,
}

#[derive(Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Inventory {
    pub active: BTreeMap<String, CopyInfo>,
    pub previous: BTreeMap<String, CopyInfo>,
    pub runtimes: BTreeMap<String, String>,
}

#[derive(Clone)]
pub struct Store {
    pub home: PathBuf,
    pub root: PathBuf,
}

pub fn exists(path: &Path) -> Result<bool> {
    match fs::symlink_metadata(path) {
        Ok(m) => {
            ensure!(
                !is_link(&m),
                "Linked destination preserved: {}",
                path.display()
            );
            Ok(true)
        }
        Err(err) if err.kind() == ErrorKind::NotFound => Ok(false),
        Err(err) => Err(err.into()),
    }
}

pub fn check_directory(path: &Path) -> Result<()> {
    ensure!(
        !exists(path)? || path.is_dir(),
        "Expected directory at {}",
        path.display()
    );
    Ok(())
}

impl Store {
    pub fn current() -> Result<Self> {
        let home = dirs::home_dir().context("Missing home directory")?;
        let root = dirs::data_local_dir()
            .context("Missing data directory")?
            .join("PersonaSwarm");
        ensure!(
            home.is_absolute() && root.is_absolute(),
            "Invalid user directories"
        );
        Ok(Self { home, root })
    }

    pub fn skill(&self, id: &str) -> Result<PathBuf> {
        let (_, _, folder) = AGENTS
            .iter()
            .find(|(key, _, _)| *key == id)
            .context("Unknown agent")?;
        let parent = self.home.join(folder);
        check_directory(&parent)?;
        check_directory(&parent.join("skills"))?;
        Ok(parent.join("skills/persona-swarm"))
    }

    pub fn previous(&self, id: &str) -> PathBuf {
        self.root.join("previous").join(id)
    }

    pub fn runtime(&self, key: &str) -> Result<PathBuf> {
        ensure!(
            key.len() == 64 && key.bytes().all(|c| c.is_ascii_hexdigit()),
            "Invalid runtime ID"
        );
        Ok(self.root.join("runtimes").join(key))
    }

    pub fn lock(&self) -> Result<File> {
        check_directory(&self.root)?;
        fs::create_dir_all(&self.root)?;
        let path = self.root.join("manager.lock");
        exists(&path)?;
        let lock = File::options()
            .write(true)
            .create(true)
            .truncate(false)
            .open(path)?;
        lock.try_lock()
            .context("Another instance is updating Persona Swarm")?;
        Ok(lock)
    }

    pub fn inventory(&self) -> Result<Inventory> {
        check_directory(&self.root)?;
        for item in ["runtimes", "previous"] {
            check_directory(&self.root.join(item))?;
        }
        let path = self.root.join("inventory.json");
        if !exists(&path)? {
            return Ok(Inventory::default());
        }
        let data: Inventory = serde_json::from_reader(File::open(path)?)
            .context("Unreadable inventory. All installations preserved")?;
        for key in data.runtimes.keys() {
            self.runtime(key)?;
        }
        for (id, info) in data.active.iter().chain(data.previous.iter()) {
            ensure!(
                AGENTS.iter().any(|(key, _, _)| key == id) && info.python.is_absolute(),
                "Invalid inventory entry"
            );
            if let Some(key) = &info.runtime {
                ensure!(
                    data.runtimes.contains_key(key) && info.python.starts_with(self.runtime(key)?),
                    "Invalid bundled runtime"
                );
            }
        }
        Ok(data)
    }

    pub fn save(&self, inventory: &Inventory) -> Result<()> {
        let mut file = NamedTempFile::new_in(&self.root)?;
        serde_json::to_writer_pretty(&mut file, inventory)?;
        file.as_file().sync_all()?;
        file.persist(self.root.join("inventory.json"))?;
        Ok(())
    }

    pub fn inspect(&self, data: &Inventory, id: &str) -> Result<&'static str> {
        let path = self.skill(id)?;
        let backup = self.previous(id);
        let Some(info) = data.active.get(id) else {
            ensure!(
                !exists(&path)? && !exists(&backup)? && !data.previous.contains_key(id),
                "Existing installation preserved"
            );
            return Ok("available");
        };
        ensure!(
            fingerprint(&path)? == info.hash,
            "Changed installation preserved"
        );
        if let Some(prev) = data.previous.get(id) {
            ensure!(
                fingerprint(&backup)? == prev.hash,
                "Changed previous installation preserved"
            );
        } else {
            ensure!(!exists(&backup)?, "Existing backup preserved");
        }
        Ok("managed")
    }
}

// Swap only verified directories. On any failed move or inventory write, reverse
// successful moves. Preserve the staging directory if restoring a move fails.
pub struct Changes {
    pub staging: Option<TempDir>,
    undo: Vec<(PathBuf, PathBuf)>,
}

impl Changes {
    pub fn new(root: &Path) -> Result<Self> {
        Ok(Self {
            staging: Some(
                tempfile::Builder::new()
                    .prefix("install-")
                    .tempdir_in(root)?,
            ),
            undo: Vec::new(),
        })
    }

    pub fn work(&self, leaf: &str) -> PathBuf {
        self.staging.as_ref().unwrap().path().join(leaf)
    }

    pub fn relocate(&mut self, from: &Path, to: &Path) -> Result<()> {
        ensure!(
            exists(from)? && !exists(to)?,
            "Unable to swap {} and {}",
            from.display(),
            to.display()
        );
        fs::create_dir_all(to.parent().context("Invalid destination")?)?;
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
        self.undo.push((to.to_owned(), from.to_owned()));
        Ok(())
    }

    pub fn finish(mut self, result: Result<()>) -> Result<()> {
        if result.is_err() {
            for (from, to) in self.undo.iter().rev() {
                if !matches!(exists(to), Ok(false)) || fs::rename(from, to).is_err() {
                    let path = self.staging.take().unwrap().keep();
                    bail!(
                        "Restore incomplete. Recovery files preserved at {}",
                        path.display()
                    );
                }
            }
        }
        result
    }
}
