//! Check interpreter ownership without replacing a user's venv launcher by its target.
use crate::store::{Inventory, Store};
use anyhow::{ensure, Context, Result};
use same_file::is_same_file;
use std::path::{Component, Path};

const MANAGED_EXE: &str = if cfg!(windows) {
    "python.exe"
} else {
    "bin/python3"
};

#[derive(Debug)]
pub struct LauncherMismatch;
impl std::fmt::Display for LauncherMismatch {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("Select the Python executable directly, without a forwarding launcher")
    }
}

// Match the account marker's pathlib.Path comparison. Resolving links would
// collapse a venv's launcher and the base Python into the same interpreter.
fn same_launcher(selected: &Path, reported: &Path) -> bool {
    #[cfg(windows)]
    {
        let folded = |part: Component<'_>| part.as_os_str().to_string_lossy().to_lowercase();
        selected
            .components()
            .map(folded)
            .eq(reported.components().map(folded))
    }
    #[cfg(not(windows))]
    {
        // pathlib preserves exactly two initial POSIX separators, which
        // std::path otherwise treats as a single root.
        let double_root = |path: &Path| {
            let bytes = path.as_os_str().as_encoded_bytes();
            bytes.starts_with(b"//") && !bytes.starts_with(b"///")
        };
        selected == reported && double_root(selected) == double_root(reported)
    }
}

pub(super) fn check_reported(selected: &Path, reported: Option<&str>) -> Result<()> {
    if reported.is_some_and(|path| same_launcher(selected, Path::new(path))) {
        return Ok(());
    }
    Err(anyhow::anyhow!(
        "Selected {} · sys.executable {}",
        selected.display(),
        reported.unwrap_or("(missing)")
    ))
    .context(LauncherMismatch)
}

pub(super) fn validate(path: &Path) -> Result<()> {
    ensure!(
        path.is_absolute()
            && !path.components().any(|c| c == Component::ParentDir)
            && path.is_file()
            && path
                .file_stem()
                .and_then(|s| s.to_str())
                .is_some_and(|s| s.to_ascii_lowercase().starts_with("python")),
        "Choose an absolute path to a trusted Python executable without parent components"
    );
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        ensure!(
            path.metadata()?.permissions().mode() & 0o111 != 0,
            "Python is not executable"
        );
    }
    #[cfg(windows)]
    ensure!(
        path.extension()
            .is_some_and(|s| s.eq_ignore_ascii_case("exe")),
        "Select python.exe"
    );
    Ok(())
}

fn points_into(path: &Path, root: &Path) -> Result<bool> {
    // Compare directory identities too, for case-insensitive filesystems and short names.
    let resolved = path.canonicalize()?;
    let directory = root.canonicalize()?;
    if resolved.starts_with(&directory) {
        return Ok(true);
    }
    let depth = directory.components().count();
    if let Some(parent) = resolved
        .ancestors()
        .find(|p| p.components().count() == depth)
    {
        return Ok(is_same_file(parent, directory)?);
    }
    Ok(false)
}

// A copied venv launcher can be independent at the file level but still
// load the base runtime. Check both CPython config locations without invoking
// the interpreter (in particular during removal of an unrelated agent).
fn venv_uses(path: &Path, root: &Path) -> Result<bool> {
    use std::io::Read;
    for dir in path.ancestors().skip(1).take(2) {
        let cfg = dir.join("pyvenv.cfg");
        if !cfg.try_exists()? {
            continue;
        }
        ensure!(cfg.is_file(), "Expected a regular pyvenv.cfg");
        let mut text = String::new();
        std::fs::File::open(cfg)?
            .take(65537)
            .read_to_string(&mut text)?;
        ensure!(text.len() <= 65536, "Oversized pyvenv.cfg");
        for line in text.lines() {
            let Some((key, value)) = line.split_once('=') else {
                continue;
            };
            if !matches!(
                key.trim().to_ascii_lowercase().as_str(),
                "home" | "executable" | "base-executable"
            ) {
                continue;
            }
            let base = Path::new(value.trim());
            if base.is_absolute() && base.try_exists()? && points_into(base, root)? {
                return Ok(true);
            }
        }
        break;
    }
    Ok(false)
}

fn same_interpreter(path: &Path, runtime: &Path) -> Result<bool> {
    let executable = runtime.join(MANAGED_EXE);
    Ok(executable.try_exists()? && is_same_file(path, executable)?)
}

pub(super) fn independent(path: &Path, store: &Store, data: &Inventory) -> Result<()> {
    validate(path)?;
    ensure!(
        !path.starts_with(&store.root)
            && !points_into(path, &store.root)?
            && !venv_uses(path, &store.root)?,
        "Choose Python outside the Manager data directory or use bundled Python"
    );
    for key in data.runtimes.keys() {
        ensure!(
            !same_interpreter(path, &store.runtime(key)?)?,
            "This interpreter belongs to Manager. Use bundled Python"
        );
    }
    Ok(())
}

// Older previews accepted symlinks into a bundle as external interpreters. Also
// account for an independent link retargeted after install. Keep these runtimes
// until all copies and backups referring to them have been replaced or removed.
pub(super) fn referenced_by_alias(data: &Inventory, runtime: &Path) -> Result<bool> {
    for copy in data.active.values().chain(data.previous.values()) {
        if copy.runtime.is_none()
            && copy.python.try_exists()?
            && (points_into(&copy.python, runtime)?
                || same_interpreter(&copy.python, runtime)?
                || venv_uses(&copy.python, runtime)?)
        {
            return Ok(true);
        }
    }
    Ok(false)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    fn executable(path: &Path, contents: &[u8]) -> Result<()> {
        fs::write(path, contents)?;
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            fs::set_permissions(path, fs::Permissions::from_mode(0o755))?;
        }
        Ok(())
    }

    #[test]
    fn reject_parent_components_and_managed_file_aliases() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let store = Store {
            home: tmp.path().into(),
            root: tmp.path().join("Manager"),
        };
        let key = "0".repeat(64);
        let managed = store.runtime(&key)?.join(MANAGED_EXE);
        fs::create_dir_all(managed.parent().unwrap())?;
        executable(&managed, b"managed")?;
        let mut data = Inventory::default();
        data.runtimes.insert(key, "fixture".into());
        let external = tmp.path().join("User Python");
        fs::create_dir(&external)?;
        let python = external.join("python.exe");
        executable(&python, b"external")?;
        independent(&python, &store, &data)?;
        let parent = external.join("..").join("User Python/python.exe");
        assert!(parent.is_file());
        assert!(independent(&parent, &store, &data).is_err());
        let alias = external.join("python3.exe");
        fs::hard_link(&managed, &alias)?;
        assert!(independent(&alias, &store, &data).is_err());
        #[cfg(unix)]
        {
            let linked = tmp.path().join("Linked");
            std::os::unix::fs::symlink(&store.root, &linked)?;
            let alias = linked.join(managed.strip_prefix(&store.root)?);
            assert!(points_into(&alias, &store.root)?);
            assert!(independent(&alias, &store, &data).is_err());
        }
        Ok(())
    }

    #[test]
    fn copied_venv_launchers_retain_their_base_for_active_and_backup_copies() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let store = Store {
            home: tmp.path().into(),
            root: tmp.path().join("Manager"),
        };
        let key = "1".repeat(64);
        let runtime = store.runtime(&key)?;
        let managed = runtime.join(MANAGED_EXE);
        let base = managed.parent().unwrap();
        fs::create_dir_all(base)?;
        executable(&managed, b"managed")?;
        let mut data = Inventory::default();
        data.runtimes.insert(key, "fixture".into());
        let venv = tmp.path().join("My Project");
        let python = venv.join(if cfg!(windows) {
            "Scripts/python.exe"
        } else {
            "bin/python3"
        });
        fs::create_dir_all(python.parent().unwrap())?;
        fs::copy(&managed, &python)?;
        assert!(!is_same_file(&python, &managed)?);
        let config = venv.join("pyvenv.cfg");
        fs::write(&config, format!("home = {}\r\n", base.display()))?;
        assert!(independent(&python, &store, &data).is_err());
        let copy = crate::store::CopyInfo {
            python: python.clone(),
            runtime: None,
            hash: "fixture".into(),
            version: "dev.3".into(),
        };
        data.active.insert("codex".into(), copy);
        assert!(referenced_by_alias(&data, &runtime)?);
        let copy = data.active.remove("codex").unwrap();
        data.previous.insert("codex".into(), copy);
        assert!(referenced_by_alias(&data, &runtime)?);
        fs::write(&config, format!("executable = {}\n", managed.display()))?;
        assert!(independent(&python, &store, &data).is_err());
        assert!(referenced_by_alias(&data, &runtime)?);
        let external = tmp.path().join("Independent Python");
        fs::create_dir(&external)?;
        fs::write(&config, format!("home = {}\n", external.display()))?;
        independent(&python, &store, &data)?;
        assert!(!referenced_by_alias(&data, &runtime)?);
        Ok(())
    }

    #[cfg(all(has_payload, unix))]
    #[test]
    fn external_launcher_is_preserved_and_old_alias_cannot_lose_its_runtime() -> Result<()> {
        use crate::manager::Action;
        use crate::payload::unpack;
        use std::os::unix::fs::symlink;
        let (_tmp, app) = crate::tests::sandbox()?;
        let codex = ["codex".to_owned()];
        let cursor = ["cursor".to_owned()];
        app.change(&codex, Action::Install(None))?;
        let bundled = app.store.inventory()?.active["codex"].python.clone();
        let launcher = app.store.home.join("python3");
        symlink(&bundled, &launcher)?;
        let install = || app.change(&cursor, Action::Install(Some(launcher.clone())));
        assert!(install().is_err());
        assert!(!app.store.skill("cursor")?.exists());
        let package = app.package.as_ref().unwrap();
        let external = app.store.home.join("User Python");
        unpack(package.python, &external, package.meta.python_bytes)?;
        let parent = external.join("bin/..").join(&package.meta.python);
        assert!(app.change(&cursor, Action::Install(Some(parent))).is_err());
        fs::remove_file(&launcher)?;
        symlink(external.join(&package.meta.python), &launcher)?;
        install()?;
        let path = app.store.inventory()?.active["cursor"].python.clone();
        assert_eq!(path, launcher);
        app.diagnose("cursor")?;

        // Recreate an alias accepted in dev.3 and keep it alive even when it
        // moves into a rollback slot.
        fs::remove_file(&launcher)?;
        symlink(&bundled, &launcher)?;
        app.change(&codex, Action::Uninstall)?;
        assert!(launcher.is_file());
        app.change(
            &cursor,
            Action::Install(Some(external.join(&package.meta.python))),
        )?;
        assert!(launcher.is_file());
        app.change(&cursor, Action::Uninstall)?;
        assert!(!bundled.exists());
        assert!(launcher.is_symlink());
        assert!(external.join(&package.meta.python).is_file());
        Ok(())
    }
}

#[cfg(test)]
mod reported_tests {
    use super::*;

    #[test]
    fn require_reported_launcher_path() {
        let selected = if cfg!(windows) {
            r"C:\project\Scripts\python.exe"
        } else {
            "/project/bin/python3"
        };
        let path = Path::new(selected);
        assert!(check_reported(path, Some(selected)).is_ok());
        assert!(check_reported(path, None).is_err());
        assert!(check_reported(path, Some(&selected.replace("project", "base"))).is_err());
        #[cfg(windows)]
        {
            assert!(check_reported(path, Some("c:/PROJECT/Scripts/python.exe")).is_ok());
            assert!(check_reported(path, Some("D:/project/Scripts/python.exe")).is_err());
            assert!(check_reported(path, Some("C:project/Scripts/python.exe")).is_err());
        }
        #[cfg(unix)]
        {
            assert!(check_reported(path, Some("/PROJECT/bin/python3")).is_err());
            assert!(check_reported(path, Some("//project/bin/python3")).is_err());
            assert!(check_reported(path, Some("/project/./bin//python3")).is_ok());
        }
    }

    #[cfg(all(has_payload, unix))]
    #[test]
    fn forwarding_shim_is_refused_before_a_working_copy_is_replaced() -> Result<()> {
        use crate::manager::Action;
        use crate::payload::unpack;
        use std::fs;
        use std::os::unix::fs::PermissionsExt;
        let (_tmp, m) = crate::tests::sandbox()?;
        let ids = ["codex".to_owned()];
        let pkg = m.package.as_ref().unwrap();
        let external = m.store.home.join("External");
        unpack(pkg.python, &external, pkg.meta.python_bytes)?;
        let python = external.join(&pkg.meta.python);
        m.change(&ids, Action::Install(Some(python.clone())))?;
        let before = m.store.inventory()?;
        let launcher = external.join("python3");
        fs::write(
            &launcher,
            b"#!/bin/sh\nexec \"$(dirname \"$0\")/bin/python3\" \"$@\"\n",
        )?;
        fs::set_permissions(&launcher, fs::Permissions::from_mode(0o755))?;
        let err = m
            .change(&ids, Action::Install(Some(launcher.clone())))
            .err()
            .expect("forwarding launcher");
        assert!(err.is::<LauncherMismatch>(), "{err:#}");
        let detail = format!("{err:#}");
        assert!(detail.contains(&python.display().to_string()));
        assert!(detail.contains(&launcher.display().to_string()));
        assert!(m.store.inventory()? == before);
        assert!(!m.store.previous("codex").exists());
        m.diagnose("codex")?;
        Ok(())
    }
}
