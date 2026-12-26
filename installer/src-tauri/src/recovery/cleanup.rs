//! Once the inventory is final, cleanup must be resumable without replaying
//! renames. Keep the expected files in pending.json until every removal succeeds.
use super::*;
use crate::payload::is_link;
use walkdir::WalkDir;

#[derive(Debug)]
pub struct CleanupRequired {
    pub removed: Vec<&'static str>,
}
impl std::fmt::Display for CleanupRequired {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "Cleanup incomplete. Check the remaining files and retry")
    }
}

// Paths are relative to one staging directory. None denotes a directory.
// Only names enumerated from disk are used for deletion, never journal paths.
#[derive(Serialize, Deserialize)]
pub(super) struct Cleanup(BTreeMap<PathBuf, Option<String>>);

fn allowed_root(path: &Path) -> bool {
    let Some(name) = path.file_name().and_then(|n| n.to_str()) else {
        return false;
    };
    name == "python"
        || AGENTS.iter().any(|(id, _, _)| {
            name == *id
                || name.strip_prefix("old-") == Some(*id)
                || name.strip_prefix("older-") == Some(*id)
        })
        || name
            .strip_prefix("old-")
            .is_some_and(|key| key.len() == 64 && key.bytes().all(|b| b.is_ascii_hexdigit()))
}

fn identity(path: &Path) -> Result<Option<String>> {
    let meta = fs::symlink_metadata(path)?;
    ensure!(
        !is_link(&meta) && (meta.is_dir() || meta.is_file()),
        "Unexpected file or link at {}",
        path.display()
    );
    meta.is_file().then(|| fingerprint(path)).transpose()
}

impl Cleanup {
    pub(super) fn capture(stage: &Path, roots: &BTreeMap<PathBuf, String>) -> Result<Self> {
        check_directory(stage)?;
        let mut entries = BTreeMap::new();
        for child in fs::read_dir(stage)? {
            let root = child?.path();
            let Some(expected) = roots.get(&root) else {
                continue;
            };
            ensure!(
                allowed_root(&root) && exists(&root)? && root.is_dir(),
                "Unexpected cleanup directory at {}",
                root.display()
            );
            for entry in WalkDir::new(&root).follow_root_links(false) {
                let path = entry?.into_path();
                entries.insert(path.strip_prefix(stage)?.to_owned(), identity(&path)?);
            }
            ensure!(
                fingerprint(&root)? == *expected,
                "Changed files preserved at {}",
                root.display()
            );
        }
        Ok(Self(entries))
    }

    pub(super) fn resume(&self, stage: &Path, roots: &BTreeMap<PathBuf, String>) -> Result<()> {
        // The process can exit after removing the stage but before clearing the journal.
        if !exists(stage)? {
            return Ok(());
        }
        let mut remaining = Vec::new();
        for child in fs::read_dir(stage)? {
            let root = child?.path();
            if !self.0.contains_key(root.strip_prefix(stage)?) {
                // Never claim unrelated siblings in the staging folder.
                continue;
            }
            ensure!(
                roots.contains_key(&root) && allowed_root(&root) && exists(&root)? && root.is_dir(),
                "Unexpected cleanup directory at {}",
                root.display()
            );
            for entry in WalkDir::new(&root)
                .follow_root_links(false)
                .contents_first(true)
            {
                let path = entry?.into_path();
                let relative = path.strip_prefix(stage)?;
                let expected = self.0.get(relative).with_context(|| {
                    format!("Unrecognized file preserved at {}", path.display())
                })?;
                ensure!(
                    &identity(&path)? == expected,
                    "Changed file preserved at {}",
                    path.display()
                );
                remaining.push((path, expected));
            }
        }
        // Preflight the entire set before deleting anything, and verify each file
        // again immediately before unlinking it. Never recursively remove a tree.
        for (path, expected) in remaining {
            // A parent replaced with a link since preflight must never redirect deletion.
            for parent in path.ancestors().skip(1) {
                check_directory(parent)?;
                if parent == stage {
                    break;
                }
            }
            ensure!(
                &identity(&path)? == expected,
                "Changed file preserved at {}",
                path.display()
            );
            if expected.is_some() {
                fs::remove_file(&path)
            } else {
                fs::remove_dir(&path)
            }
            .with_context(|| format!("Unable to remove {}", path.display()))?;
        }
        match fs::remove_dir(stage) {
            Ok(()) => Ok(()),
            Err(e) if e.kind() == ErrorKind::DirectoryNotEmpty => {
                for child in fs::read_dir(stage)? {
                    let path = child?.path();
                    ensure!(
                        !self.0.contains_key(path.strip_prefix(stage)?),
                        "New files preserved at {}",
                        path.display()
                    );
                }
                Ok(())
            }
            Err(e) => Err(e.into()),
        }
    }
}
