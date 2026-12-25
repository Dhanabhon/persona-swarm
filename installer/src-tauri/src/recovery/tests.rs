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
    let live = store.skill("codex")?;
    let backup = store.previous("codex");
    let mut data = if phase == "install" {
        Inventory::default()
    } else {
        initial(store, matches!(phase, "rollback" | "uninstall"))?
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
        "uninstall" => {
            changes.relocate(&backup, &changes.work("older-codex"))?;
            changes.relocate(&live, &changes.work("old-codex"))?;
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
        if phase == "install" {
            assert_eq!(state, "available");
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
