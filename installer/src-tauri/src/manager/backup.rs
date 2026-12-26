//! Review a backup without launching its interpreter. Recheck the same
//! inventory and consent under the lock before allowing a restore.
use super::{python_path, CopyInfo, Inventory, Store};
use anyhow::{ensure, Context, Result};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fmt;
use std::path::{Path, PathBuf};

#[derive(Clone, Debug, Deserialize, Eq, PartialEq, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Backup {
    version: String,
    python: PathBuf,
    bundled: bool,
    pub(super) available: bool,
}

impl Backup {
    pub(super) fn describe(copy: &CopyInfo, store: &Store, data: &Inventory) -> Self {
        let bundled = copy.runtime.is_some();
        let available = if bundled {
            python_path::validate(&copy.python)
        } else {
            python_path::independent(&copy.python, store, data)
        }
        .is_ok();
        Self {
            version: copy.version.clone(),
            python: copy.python.clone(),
            bundled,
            available,
        }
    }
}

#[derive(Debug)]
pub struct BackupUnavailable(String);
impl BackupUnavailable {
    pub(super) fn new(id: &str, python: &Path) -> Self {
        Self(format!("{id} · {}", python.display()))
    }
}
impl fmt::Display for BackupUnavailable {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}
impl std::error::Error for BackupUnavailable {}

pub(super) fn check_review(
    store: &Store,
    data: &Inventory,
    ids: &[String],
    expected: &BTreeMap<String, Backup>,
    trust: bool,
) -> Result<()> {
    for id in ids {
        let copy = data
            .previous
            .get(id)
            .with_context(|| BackupUnavailable(format!("{id} · No backup remains")))?;
        let backup = Backup::describe(copy, store, data);
        verify(&backup, expected.get(id), trust)
            .with_context(|| BackupUnavailable::new(id, &copy.python))?;
    }
    if ids.len() != expected.len() {
        anyhow::bail!(BackupUnavailable("Unexpected backup selection".into()));
    }
    Ok(())
}

fn verify(backup: &Backup, expected: Option<&Backup>, trust: bool) -> Result<()> {
    ensure!(backup.available, "Backup interpreter unavailable");
    ensure!(
        Some(backup) == expected,
        "The backup changed. Refresh and review it again"
    );
    ensure!(
        backup.bundled || trust,
        "Confirm the external Python interpreter"
    );
    Ok(())
}

#[cfg(all(test, has_payload))]
mod tests {
    use super::*;
    use crate::manager::{Action, Manager};
    use crate::payload::{unpack, VERSION};
    use crate::tests::sandbox;
    use std::fs;

    fn review(m: &Manager) -> Result<BTreeMap<String, Backup>> {
        // Include serialization: the confirmation round-trips these values via IPC.
        let status = serde_json::to_value(m.status()?)?;
        let mut result = BTreeMap::new();
        for agent in status["agents"].as_array().unwrap() {
            if !agent["previous"].is_null() {
                let copy: Backup = serde_json::from_value(agent["previous"].clone())?;
                assert_eq!(agent["canRollback"], copy.available);
                result.insert(agent["id"].as_str().unwrap().to_owned(), copy);
            }
        }
        Ok(result)
    }

    #[test]
    fn restore_requires_current_review_and_trust_before_using_external_python() -> Result<()> {
        let (_tmp, m) = sandbox()?;
        let ids = ["codex".to_owned(), "cursor".to_owned()];
        let package = m.package.as_ref().unwrap();
        let dir = m.store.home.join("External");
        unpack(package.python, &dir, package.meta.python_bytes)?;
        let external = dir.join(&package.meta.python);
        m.change(&ids, Action::Install(Some(external.clone())))?;
        m.change(&ids, Action::Install(None))?;
        let active = m.store.inventory()?;
        let expected = review(&m)?;
        assert_eq!(expected.len(), 2);
        assert_eq!(expected["codex"].python, external);
        assert_eq!(expected["codex"].version, VERSION);
        assert!(!expected["codex"].bundled);
        assert!(expected["codex"].available);
        let refuse = |details: &BTreeMap<String, Backup>, trust: bool| -> Result<()> {
            let error = m
                .rollback_reviewed(&ids, details, trust)
                .err()
                .expect("restore must be refused");
            assert!(error.is::<BackupUnavailable>(), "{error:#}");
            assert!(m.store.inventory()? == active);
            Ok(())
        };
        refuse(&expected, false)?;
        let mut stale = expected.clone();
        stale.get_mut("cursor").unwrap().version = "old".into();
        refuse(&stale, true)?;
        stale.remove("cursor");
        refuse(&stale, true)?;
        let mut extra = expected.clone();
        extra.insert("claude-code".into(), expected["codex"].clone());
        refuse(&extra, true)?;
        let mut changed = expected.clone();
        changed.get_mut("cursor").unwrap().python = m.store.home.join("another/python3");
        refuse(&changed, true)?;

        // Moving a venv between review and confirmation must invalidate both
        // the open dialog and the next status, leaving diagnostics operational.
        let moved = external.with_extension("moved");
        fs::rename(&external, &moved)?;
        let unavailable = review(&m)?;
        assert!(!unavailable["codex"].available);
        assert_eq!(unavailable["cursor"].python, external);
        refuse(&expected, true)?;
        refuse(&unavailable, true)?;
        m.diagnose("codex")?;
        fs::rename(&moved, &external)?;
        assert_eq!(review(&m)?, expected);
        m.rollback_reviewed(&ids, &expected, true)?;
        assert_eq!(m.store.inventory()?.active["codex"].python, external);
        m.diagnose("cursor")?;
        let bundled = review(&m)?;
        assert!(bundled["codex"].bundled);
        m.rollback_reviewed(&ids, &bundled, false)?;
        m.diagnose("codex")?;
        Ok(())
    }
}
