use super::*;
use crate::manager::Manager;
use crate::store::CopyInfo;
use std::process::Command;

fn fixture(home: &Path) -> Store {
    Store {
        home: home.into(),
        root: home.join("Manager Data"),
    }
}

fn copy(store: &Store, path: &Path, version: &str) -> Result<CopyInfo> {
    fs::create_dir_all(path)?;
    fs::write(path.join("SKILL.md"), version)?;
    Ok(CopyInfo {
        version: version.into(),
        python: store.home.join("External/python3"),
        hash: fingerprint(path)?,
        runtime: None,
    })
}

fn initial(store: &Store, backup: bool) -> Result<Inventory> {
    let mut data = Inventory::default();
    data.active
        .insert("codex".into(), copy(store, &store.skill("codex")?, "one")?);
    if backup {
        data.previous.insert(
            "codex".into(),
            copy(store, &store.previous("codex"), "previous")?,
        );
    }
    store.save(&data)?;
    Ok(data)
}

fn interrupt(store: &Store, phase: &str) -> Result<()> {
    let _lock = store.lock()?;
    if phase == "partial-cleanup" {
        partial_cleanup(store)?;
        std::process::exit(73);
    }
    let live = store.skill("codex")?;
    let backup = store.previous("codex");
    let mut data = if phase == "install" {
        Inventory::default()
    } else {
        initial(
            store,
            matches!(phase, "rollback" | "uninstall" | "committed-uninstall"),
        )?
    };
    if phase == "undo-reinstall" {
        data.previous
            .insert("codex".into(), copy(store, &backup, "one")?);
        store.save(&data)?;
    }
    let mut changes = Changes::new(store)?;
    let new = changes.work("codex");
    match phase {
        "install" => {
            copy(store, &new, "one")?;
            changes.relocate(&new, &live)?;
        }
        "rollback" => {
            changes.relocate(&live, &new)?;
            changes.relocate(&backup, &live)?;
            changes.relocate(&new, &backup)?;
        }
        "uninstall" | "committed-uninstall" => {
            changes.relocate(&backup, &changes.work("older-codex"))?;
            changes.relocate(&live, &changes.work("old-codex"))?;
            if phase == "committed-uninstall" {
                // dev.4 persisted only the rename journal at this point.
                changes.commit(&Inventory::default())?;
            }
        }
        "undo-reinstall" => {
            // Failure to persist an unchanged inventory, followed by an exit
            // after undoing just the final rename of the reinstall.
            copy(store, &new, "one")?;
            changes.relocate(&backup, &changes.work("older-codex"))?;
            changes.relocate(&live, &backup)?;
            changes.relocate(&new, &live)?;
            changes.journal.after = Some(data.clone());
            changes.journal.write(store)?;
            changes.journal.begin_rollback(store)?;
            fs::rename(&live, &new)?;
            changes.journal.moves.pop();
            changes.journal.write(store)?;
        }
        "update" | "committed" => {
            let next = copy(store, &new, "two")?;
            changes.relocate(&live, &backup)?;
            changes.relocate(&new, &live)?;
            if phase == "committed" {
                let old = data.active.insert("codex".into(), next).unwrap();
                data.previous.insert("codex".into(), old);
                changes.commit(&data)?;
            }
        }
        _ => bail!("Invalid test phase"),
    }
    // No destructors, no finish(), no in-memory undo. The OS drops the lock.
    std::process::exit(73)
}

#[test]
fn recover_after_process_exit() -> Result<()> {
    const MODE: &str = "PERSONA_SWARM_TEST_EXIT_PHASE";
    if let Ok(mode) = std::env::var(MODE) {
        let home = std::env::current_dir()?.canonicalize()?;
        ensure!(
            home.ends_with("ทดสอบ Recovery") && fs::read_dir(&home)?.next().is_none(),
            "Test requires a disposable directory"
        );
        return interrupt(&fixture(&home), &mode);
    }
    for phase in [
        "install",
        "update",
        "rollback",
        "uninstall",
        "committed",
        "undo-reinstall",
        "partial-cleanup",
        "committed-uninstall",
    ] {
        let tmp = tempfile::tempdir()?;
        let home = tmp.path().join("ทดสอบ Recovery");
        fs::create_dir(&home)?;
        let child = Command::new(std::env::current_exe()?)
            .current_dir(&home)
            .env(MODE, phase)
            .args([
                "--exact",
                "recovery::tests::recover_after_process_exit",
                "--nocapture",
            ])
            .output()?;
        assert_eq!(
            child.status.code(),
            Some(73),
            "{phase} {}",
            String::from_utf8_lossy(&child.stderr)
        );
        let app = Manager {
            store: fixture(&home.canonicalize()?),
            package: None,
        };
        let store = &app.store;
        assert!(store.root.join(PENDING).is_file());
        let status = serde_json::to_value(app.status()?)?;
        assert_eq!(status["recovered"], true, "{phase}");
        assert!(!store.root.join(PENDING).exists());
        let data = store.inventory()?;
        let state = store.inspect(&data, "codex")?;
        if matches!(phase, "install" | "partial-cleanup" | "committed-uninstall") {
            assert_eq!(state, "available");
            assert!(!fs::read_dir(&store.root)?
                .flatten()
                .any(|e| e.file_name().to_string_lossy().starts_with("install-")));
        } else {
            assert_eq!(state, "managed");
            assert_eq!(
                data.active["codex"].version,
                if phase == "committed" { "two" } else { "one" }
            );
            assert_eq!(
                data.previous.get("codex").map(|c| c.version.as_str()),
                match phase {
                    "rollback" | "uninstall" => Some("previous"),
                    "committed" | "undo-reinstall" => Some("one"),
                    _ => None,
                }
            );
        }
        assert_eq!(serde_json::to_value(app.status()?)?["recovered"], false);
    }
    Ok(())
}

#[test]
fn protect_changes_and_resume_after_interruption() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let store = fixture(tmp.path());
    let lock = store.lock()?;
    assert!(store.lock().is_err());
    let data = initial(&store, false)?;
    let live = store.skill("codex")?;
    let backup = store.previous("codex");
    let mut changes = Changes::new(&store)?;
    changes.relocate(&live, &backup)?;
    let note = backup.join("handwritten.txt");
    fs::write(&note, "keep")?;
    drop(lock);
    assert!(store.lock().is_err());
    assert_eq!(fs::read_to_string(&note)?, "keep");
    assert!(store.root.join(PENDING).exists());
    fs::rename(note, tmp.path().join("saved-note"))?;
    // Interrupt rollback itself after the reverse move, before shrinking the journal.
    fs::rename(&backup, &live)?;
    assert!(store.lock()?.recovered);
    assert_eq!(store.inspect(&data, "codex")?, "managed");
    Ok(())
}

#[test]
fn reject_out_of_scope_journal() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let store = fixture(tmp.path());
    let lock = store.lock()?;
    let original = tmp.path().join("private");
    let target = tmp.path().join("other");
    let saved = copy(&store, &original, "private")?;
    let mut changes = Changes::new(&store)?;
    changes.journal.moves.push(Movement {
        from: target.clone(),
        to: original.clone(),
        hash: saved.hash,
    });
    changes.journal.write(&store)?;
    drop(lock);
    assert!(store.lock().is_err());
    assert!(!target.exists());
    assert_eq!(fs::read_to_string(original.join("SKILL.md"))?, "private");
    Ok(())
}

#[test]
fn legacy_interrupted_upgrade_requires_exact_sole_backup() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let store = fixture(tmp.path());
    fs::create_dir_all(&store.root)?;
    let data = initial(&store, false)?;
    let live = store.skill("codex")?;
    let backup = store.previous("codex");
    fs::create_dir_all(backup.parent().unwrap())?;
    fs::rename(&live, &backup)?;
    fs::write(backup.join("SKILL.md"), "edited")?;
    assert!(!store.lock()?.recovered);
    assert!(backup.exists() && !live.exists());
    fs::write(backup.join("SKILL.md"), "one")?;
    assert!(store.lock()?.recovered);
    assert_eq!(store.inspect(&data, "codex")?, "managed");
    Ok(())
}
#[test]
fn changed_backup_never_displaces_new_copy_during_recovery() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let store = fixture(tmp.path());
    let lock = store.lock()?;
    initial(&store, false)?;
    let live = store.skill("codex")?;
    let backup = store.previous("codex");
    let mut changes = Changes::new(&store)?;
    let fresh = changes.work("codex");
    copy(&store, &fresh, "two")?;
    changes.relocate(&live, &backup)?;
    changes.relocate(&fresh, &live)?;
    fs::write(backup.join("note.txt"), "keep")?;
    drop(lock);
    assert!(store.lock().is_err());
    assert_eq!(fs::read_to_string(live.join("SKILL.md"))?, "two");
    assert_eq!(fs::read_to_string(backup.join("note.txt"))?, "keep");
    assert!(store.root.join(PENDING).exists());
    Ok(())
}
#[test]
fn preserve_edits_before_during_and_after_removal() -> Result<()> {
    for phase in ["before", "during", "after", "unrelated"] {
        let tmp = tempfile::tempdir()?;
        let store = fixture(tmp.path());
        let _guard = store.lock()?;
        let data = initial(&store, false)?;
        let live = store.skill("codex")?;
        let mut changes = Changes::new(&store)?;
        let old = changes.work("old-codex");
        let hash = &data.active["codex"].hash;
        if phase == "before" {
            fs::write(live.join("note"), "keep")?;
            let result = changes.relocate_checked(&live, &old, hash);
            assert!(changes.finish(result).is_err());
            assert_eq!(fs::read_to_string(live.join("note"))?, "keep");
            continue;
        }
        changes.relocate_checked(&live, &old, hash)?;
        let unrelated = phase == "unrelated";
        let note = if unrelated {
            changes.work("note")
        } else {
            old.join("note")
        };
        if phase == "during" {
            fs::write(&note, "keep")?;
        }
        let result = changes.commit(&Inventory::default());
        assert_eq!(result.is_ok(), phase != "during");
        if phase != "during" {
            fs::write(&note, "keep")?;
        }
        assert_eq!(changes.finish(result).is_ok(), unrelated);
        assert_eq!(fs::read_to_string(note)?, "keep");
        assert_eq!(store.root.join(PENDING).exists(), !unrelated);
        assert_eq!(old.exists(), !unrelated);
    }
    Ok(())
}

#[test]
fn failed_update_preflights_all_directories_before_undo() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let store = fixture(tmp.path());
    let _guard = store.lock()?;
    initial(&store, false)?;
    let live = store.skill("codex")?;
    let backup = store.previous("codex");
    let mut changes = Changes::new(&store)?;
    let fresh = changes.work("codex");
    copy(&store, &fresh, "two")?;
    changes.relocate(&live, &backup)?;
    changes.relocate(&fresh, &live)?;
    fs::write(backup.join("note"), "keep")?;
    let err = changes
        .finish(Err(anyhow::anyhow!("mock save failure")))
        .unwrap_err();
    assert!(err.is::<RecoveryRequired>());
    assert_eq!(fs::read_to_string(live.join("SKILL.md"))?, "two");
    assert_eq!(fs::read_to_string(backup.join("note"))?, "keep");
    assert!(store.root.join(PENDING).is_file());
    Ok(())
}

#[cfg(all(unix, has_payload))]
#[test]
fn readonly_scripts_report_partial_uninstall_and_retry_under_lock() -> Result<()> {
    use crate::manager::Action;
    use std::os::unix::fs::PermissionsExt;

    let (_temp, app) = crate::tests::sandbox()?;
    let ids = ["codex".to_owned()];
    app.change(&ids, Action::Install(None))?;
    let store = &app.store;
    let scripts = store.skill("codex")?.join("scripts");
    let permissions = scripts.metadata()?.permissions();
    fs::set_permissions(&scripts, fs::Permissions::from_mode(0o555))?;
    let result = app.change(&ids, Action::Uninstall);
    let pending = store.root.join(PENDING);
    let stage = fs::read_dir(&store.root)?
        .flatten()
        .map(|e| e.path())
        .find(|p| p.join("old-codex/scripts").is_dir());
    let retry = app.status();

    // Some CI runners can delete read-only contents (for example root).
    // No leftovers is a successful cleanup on those machines.
    let Some(stage) = stage else {
        result?;
        retry?;
        assert!(!pending.exists());
        return Ok(());
    };
    let remaining = stage.join("old-codex/scripts");
    fs::set_permissions(&remaining, permissions)?;
    for err in [result.err(), retry.err()] {
        let err = err.context("Unreported cleanup failure")?;
        assert!(err.is::<CleanupRequired>(), "{err:#}");
        assert!(format!("{err:#}").contains(&remaining.display().to_string()));
        let message = crate::command_error(err);
        assert_eq!(message["kind"], "cleanup");
        assert_eq!(message["removed"], serde_json::json!(["Codex"]));
    }
    assert!(pending.is_file() && fs::read_dir(&remaining)?.next().is_some());
    assert!(store.inventory()?.active.is_empty());
    assert!(!store.skill("codex")?.exists());
    let status = serde_json::to_value(app.status()?)?;
    assert_eq!(status["recovered"], true);
    assert!(!pending.exists() && !stage.exists());
    assert_eq!(store.inspect(&store.inventory()?, "codex")?, "available");
    assert!(!store.lock()?.recovered);
    Ok(())
}

// Set up the exact committed cleanup phase and remove just one owned file.
// On retry a whole-tree fingerprint would no longer match.
fn partial_cleanup(store: &Store) -> Result<PathBuf> {
    let live = store.skill("codex")?;
    let mut data = initial(store, false)?;
    fs::write(live.join("first.txt"), "first")?;
    let hash = fingerprint(&live)?;
    data.active.get_mut("codex").unwrap().hash = hash.clone();
    store.save(&data)?;
    let mut changes = Changes::new(store)?;
    let old = changes.work("old-codex");
    changes.relocate_checked(&live, &old, &hash)?;
    changes.commit(&Inventory::default())?;
    let journal = &mut changes.journal;
    journal.prepared.insert(old.clone(), hash);
    journal.cleanup = Some(Cleanup::capture(&journal.stage, &journal.prepared)?);
    journal.write(store)?;
    fs::remove_file(old.join("first.txt"))?;
    Ok(old)
}

#[test]
fn cleanup_retry_protects_new_changed_and_linked_files() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let store = fixture(tmp.path());
    let lock = store.lock()?;
    let old = partial_cleanup(&store)?;
    let original = old.join("SKILL.md");
    let note = old.join("user.txt");
    fs::write(&note, "preserve")?;
    drop(lock);
    assert!(store.lock().err().unwrap().is::<CleanupRequired>());
    assert_eq!(fs::read_to_string(&note)?, "preserve");
    assert_eq!(fs::read_to_string(&original)?, "one");
    fs::rename(&note, tmp.path().join("user-backup.txt"))?;
    fs::write(&original, "edited")?;
    assert!(store.lock().err().unwrap().is::<CleanupRequired>());
    assert_eq!(fs::read_to_string(&original)?, "edited");
    #[cfg(unix)]
    {
        let outside = tmp.path().join("outside");
        fs::write(&outside, "one")?;
        fs::rename(&original, tmp.path().join("edited.md"))?;
        std::os::unix::fs::symlink(&outside, &original)?;
        assert!(store.lock().err().unwrap().is::<CleanupRequired>());
        assert!(original.is_symlink());
        assert_eq!(fs::read_to_string(outside)?, "one");
        fs::remove_file(&original)?;
    }
    fs::write(&original, "one")?;
    assert!(store.lock()?.recovered);
    assert!(!old.exists() && !store.root.join(PENDING).exists());
    Ok(())
}

#[test]
fn cleanup_retry_after_stage_has_been_removed() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let store = fixture(tmp.path());
    let lock = store.lock()?;
    let old = partial_cleanup(&store)?;
    fs::remove_file(old.join("SKILL.md"))?;
    fs::remove_dir(&old)?;
    fs::remove_dir(old.parent().unwrap())?;
    drop(lock);
    assert!(store.lock()?.recovered);
    assert!(!store.root.join(PENDING).exists());
    assert!(!store.lock()?.recovered);
    Ok(())
}

#[cfg(windows)]
#[test]
fn cleanup_retries_after_windows_file_lock_is_released() -> Result<()> {
    use std::os::windows::fs::OpenOptionsExt;

    let tmp = tempfile::tempdir()?;
    let store = fixture(tmp.path());
    let guard = store.lock()?;
    let old = partial_cleanup(&store)?;
    let path = old.join("SKILL.md");
    // Allow hash verification, but deny FILE_SHARE_DELETE until the app exits.
    let reader = File::options().read(true).share_mode(1).open(&path)?;
    drop(guard);
    let error = store.lock().err().context("Locked file removed")?;
    assert!(error.is::<CleanupRequired>());
    assert!(format!("{error:#}").contains(&path.display().to_string()));
    assert!(path.is_file() && store.root.join(PENDING).is_file());
    drop(reader);
    assert!(store.lock()?.recovered);
    assert!(!old.exists() && !store.root.join(PENDING).exists());
    Ok(())
}

#[test]
fn cleanup_rejects_an_unrecorded_root_even_if_its_contents_match() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let store = fixture(tmp.path());
    let guard = store.lock()?;
    let old = partial_cleanup(&store)?;
    let pending = store.root.join(PENDING);
    let mut journal: Journal = serde_json::from_reader(File::open(&pending)?)?;
    journal.prepared.clear();
    journal.write(&store)?;
    drop(guard);
    assert!(store.lock().err().unwrap().is::<CleanupRequired>());
    assert_eq!(fs::read_to_string(old.join("SKILL.md"))?, "one");
    assert!(pending.is_file());
    Ok(())
}
