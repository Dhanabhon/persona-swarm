//! The Python command line can add import caches, even during interpreter startup.
//! A cache is executable code. Never trust or run it based on its name or header.
use super::{fingerprint, hash_tree, is_link};
use anyhow::{ensure, Result};
use std::fs::{self, File};
use std::io::Read;
use std::path::{Path, PathBuf};
use std::time::UNIX_EPOCH;

// Recognize normal CPython timestamp caches only. Unknown contents, empty folders,
// links, and caches without a corresponding source remain part of the strict hash.
pub(super) fn generated(directory: &Path) -> Result<bool> {
    let mut found = false;
    for entry in fs::read_dir(directory)? {
        let entry = entry?;
        let file = fs::symlink_metadata(entry.path())?;
        if is_link(&file) || !file.is_file() || file.len() <= 17 {
            return Ok(false);
        }
        let name = entry.file_name();
        let Some(stem) = name.to_str().and_then(|n| n.strip_suffix(".pyc")) else {
            return Ok(false);
        };
        let stem = stem
            .strip_suffix(".opt-1")
            .or_else(|| stem.strip_suffix(".opt-2"))
            .unwrap_or(stem);
        let Some((module, tag)) = stem.rsplit_once(".cpython-") else {
            return Ok(false);
        };
        let tag = tag.strip_suffix('t').unwrap_or(tag);
        if module.is_empty()
            || module.contains('.')
            || !tag.starts_with('3')
            || tag.len() != 3
            || !tag.bytes().all(|b| b.is_ascii_digit())
        {
            return Ok(false);
        }
        let source = directory.with_file_name(format!("{module}.py"));
        let Ok(meta) = fs::symlink_metadata(source) else {
            return Ok(false);
        };
        if is_link(&meta) || !meta.is_file() {
            return Ok(false);
        }
        let modified = meta.modified()?.duration_since(UNIX_EPOCH)?.as_secs() as u32;
        let mut header = [0; 17];
        File::open(entry.path())?.read_exact(&mut header)?;
        // PEP 552 timestamp format, followed by the marshalled code tag.
        if header[2..8] != [b'\r', b'\n', 0, 0, 0, 0]
            || header[8..12] != modified.to_le_bytes()
            || header[12..16] != (meta.len() as u32).to_le_bytes()
            || header[16] & 0x7f != b'c'
        {
            return Ok(false);
        }
        found = true;
    }
    Ok(found)
}

fn candidates(root: &Path, expected: &str) -> Result<Option<Vec<PathBuf>>> {
    if fingerprint(root)? == expected {
        return Ok(Some(Vec::new()));
    }
    let mut caches = Vec::new();
    let actual = hash_tree(root, Some(&mut caches))?;
    Ok((actual == expected && !caches.is_empty()).then_some(caches))
}

// Status only. Running Python or moving/removing a copy requires isolation first.
pub fn matches_installation(root: &Path, expected: &str) -> Result<bool> {
    Ok(candidates(root, expected)?.is_some())
}

// Caller holds manager.lock. Preserve even plausible-looking caches outside the
// import path before checking the entire tree again. A partial move is retryable.
pub fn isolate_bytecode(root: &Path, expected: &str, store_root: &Path) -> Result<()> {
    let Some(caches) = candidates(root, expected)? else {
        anyhow::bail!("Modified installation preserved at {}", root.display());
    };
    if caches.is_empty() {
        return Ok(());
    }
    let backups = store_root.join("bytecode-backups");
    crate::store::check_directory(&backups)?;
    fs::create_dir_all(&backups)?;
    let backup = tempfile::tempdir_in(backups)?.keep();
    for cache in caches {
        let dest = backup.join(cache.strip_prefix(root)?);
        fs::create_dir_all(dest.parent().unwrap())?;
        fs::rename(cache, dest)?;
    }
    ensure!(
        fingerprint(root)? == expected,
        "Installation changed during cache recovery"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_source_matched_cache_folders_of_an_intact_copy_are_isolated() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let root = temp.path().join("skill");
        fs::create_dir(&root)?;
        let source = root.join("worker.py");
        fs::write(&source, b"pass")?;
        let expected = fingerprint(&root)?;
        let cache = root.join("__pycache__");
        fs::create_dir(&cache)?;
        let file = cache.join("worker.cpython-311.pyc");
        fs::write(&file, b"unrecognized data in an apparent cache")?;
        assert!(!matches_installation(&root, &expected)?);
        let mut header = vec![167, 13, 13, 10, 0, 0, 0, 0];
        let modified = source.metadata()?.modified()?.duration_since(UNIX_EPOCH)?;
        header.extend((modified.as_secs() as u32).to_le_bytes());
        header.extend(4u32.to_le_bytes());
        header.extend([0xe3, 0]);
        fs::write(&file, &header)?;
        assert!(matches_installation(&root, &expected)?);
        // Keep all bytes, including a plausible header. Never execute this file.
        assert!(file.exists());
        let note = cache.join("notes.txt");
        fs::write(&note, "keep")?;
        assert!(!matches_installation(&root, &expected)?);
        assert!(isolate_bytecode(&root, &expected, temp.path()).is_err());
        assert_eq!(fs::read(&note)?, b"keep");
        fs::remove_file(note)?;
        fs::write(&source, b"edit")?;
        assert!(isolate_bytecode(&root, &expected, temp.path()).is_err());
        assert_eq!(fs::read(&file)?, header);
        assert!(!temp.path().join("bytecode-backups").exists());
        Ok(())
    }

    #[cfg(unix)]
    #[test]
    fn linked_bytecode_is_never_ignored() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let root = temp.path().join("skill");
        fs::create_dir(&root)?;
        fs::write(root.join("worker.py"), b"pass")?;
        let expected = fingerprint(&root)?;
        fs::create_dir(root.join("__pycache__"))?;
        let linked = root.join("__pycache__/worker.cpython-311.pyc");
        std::os::unix::fs::symlink(root.join("worker.py"), &linked)?;
        assert!(matches_installation(&root, &expected).is_err());
        assert!(isolate_bytecode(&root, &expected, temp.path()).is_err());
        assert!(linked.is_symlink());
        Ok(())
    }

    #[cfg(has_payload)]
    #[test]
    fn unflagged_doctor_and_legacy_imports_preserve_managed_lifecycle() -> Result<()> {
        use crate::manager::Action;
        use std::process::Command;
        let (_temp, app) = crate::tests::sandbox()?;
        let ids = ["codex".into()];
        app.change(&ids, Action::Install(None))?;
        let data = app.store.inventory()?;
        let active = &data.active["codex"];
        let skill = app.store.skill("codex")?;
        let scripts = skill.join("scripts");
        // No -B. The CLI disables bytecode writes before importing local modules,
        // but starting the bundled Python can already have created stdlib caches.
        let launch = |args: &[&str]| {
            Command::new(&active.python)
                .current_dir(&scripts)
                .env("HOME", &app.store.home)
                .args(["-Es"])
                .args(args)
                .output()
        };
        let result = launch(&["doctor.py", "--project", app.store.home.to_str().unwrap()])?;
        assert!(
            result.status.success(),
            "{}",
            String::from_utf8_lossy(&result.stderr)
        );
        let cache = scripts.join("__pycache__");
        assert!(!cache.exists());
        // Reproduce the local imports made by earlier Manager-installed copies.
        assert!(launch(&["-c", "import runtime_info, video_tools"])?
            .status
            .success());
        let file = fs::read_dir(&cache)?.next().unwrap()?.path();
        let original = fs::read(&file)?;
        let runtime = active.runtime.as_ref().unwrap();
        let interpreter = app.store.runtime(runtime)?;
        assert!(matches_installation(&skill, &active.hash)?);
        assert!(matches_installation(&interpreter, &data.runtimes[runtime])?);
        let status = serde_json::to_value(app.status()?)?;
        assert_eq!(status["agents"][0]["state"], "managed");
        assert!(file.exists(), "Status must be read-only");
        app.diagnose("codex")?;
        assert_eq!(fingerprint(&skill)?, active.hash);
        assert_eq!(fingerprint(&interpreter)?, data.runtimes[runtime]);
        assert!(
            walkdir::WalkDir::new(app.store.root.join("bytecode-backups"))
                .into_iter()
                .flatten()
                .any(|e| e.path().ends_with(file.strip_prefix(&skill).unwrap())
                    && fs::read(e.path()).unwrap() == original)
        );
        app.change(&ids, Action::Install(None))?;
        app.change(&ids, Action::Rollback)?;
        app.change(&ids, Action::Uninstall)?;
        assert!(!skill.exists());
        Ok(())
    }
}
