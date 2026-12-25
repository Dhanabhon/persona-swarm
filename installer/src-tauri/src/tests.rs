use crate::manager::{Action, Manager};
use crate::payload::{embedded, unpack};
use crate::store::Store;
use anyhow::Result;
use std::fs;
use std::io::{Cursor, Write};
use tempfile::{tempdir, TempDir};

pub(crate) fn sandbox() -> Result<(TempDir, Manager<'static>)> {
    let temp = tempdir()?;
    let home = temp.path().join("ทดสอบ Manager's home");
    fs::create_dir(&home)?;
    let root = home.join("Local Data/PersonaSwarm");
    let manager = Manager {
        store: Store { home, root },
        package: embedded()?,
    };
    Ok((temp, manager))
}

#[test]
fn agent_hints_require_host_files_and_are_independent_of_skill_ownership() -> Result<()> {
    let (_tmp, app) = sandbox()?;
    let home = &app.store.home;
    for folder in [".codex", ".agents", ".claude", ".cursor"] {
        fs::create_dir(home.join(folder))?;
    }
    let status = serde_json::to_value(app.status()?)?;
    for agent in status["agents"].as_array().unwrap() {
        assert_eq!(agent["detected"], false);
        assert_eq!(agent["state"], "available");
    }
    for id in ["codex", "claude-code", "cursor"] {
        let path = app.store.skill(id)?;
        fs::create_dir_all(&path)?;
        fs::write(path.join("SKILL.md"), "manual copy")?;
    }
    fs::create_dir(home.join(".cursor/cli-config.json"))?;
    let status = serde_json::to_value(app.status()?)?;
    for agent in status["agents"].as_array().unwrap() {
        assert_eq!(agent["detected"], false);
        assert_eq!(agent["state"], "conflict");
    }

    for (id, marker) in [
        ("codex", ".codex/config.toml"),
        ("claude-code", ".claude/settings.json"),
        ("cursor", ".cursor/argv.json"),
    ] {
        let file = home.join(marker);
        fs::write(&file, "{}")?;
        let status = serde_json::to_value(app.status()?)?;
        for agent in status["agents"].as_array().unwrap() {
            assert_eq!(agent["detected"], agent["id"] == id);
            assert_eq!(agent["state"], "conflict");
        }
        fs::remove_file(file)?;
    }
    Ok(())
}

#[test]
fn reject_unknown_targets_and_unowned_files() -> Result<()> {
    let (_tmp, app) = sandbox()?;
    for ids in [
        vec![],
        vec!["../../etc".into()],
        vec!["codex".into(), "codex".into()],
    ] {
        assert!(app.change(&ids, Action::Install(None)).is_err());
    }
    let path = app.store.skill("codex")?;
    fs::create_dir_all(&path)?;
    let sentinel = path.join("manager-runtime.json");
    fs::write(&sentinel, "not managed")?;
    let agents = ["cursor".to_owned(), "codex".to_owned()];
    for op in [Action::Install(None), Action::Uninstall, Action::Rollback] {
        assert!(app.change(&agents, op).is_err());
    }
    assert_eq!(fs::read_to_string(sentinel)?, "not managed");
    assert!(!app.store.skill("cursor")?.exists());
    Ok(())
}

#[test]
fn invalid_archive_never_writes_outside_stage() -> Result<()> {
    let dir = tempdir()?;
    let mut writer = zip::ZipWriter::new(Cursor::new(Vec::new()));
    writer.start_file("../escape", zip::write::SimpleFileOptions::default())?;
    writer.write_all(b"x")?;
    let bytes = writer.finish()?.into_inner();
    assert!(unpack(&bytes, &dir.path().join("stage"), 1).is_err());
    assert!(!dir.path().join("escape").exists());
    Ok(())
}

#[cfg(unix)]
#[test]
fn refuse_linked_destinations() -> Result<()> {
    let (_tmp, app) = sandbox()?;
    let elsewhere = app.store.home.join("do not modify");
    fs::create_dir(&elsewhere)?;
    std::os::unix::fs::symlink(&elsewhere, app.store.home.join(".agents"))?;
    assert!(app
        .change(&["codex".into()], Action::Install(None))
        .is_err());
    assert_eq!(fs::read_dir(elsewhere)?.count(), 0);
    Ok(())
}

#[test]
fn undo_moves_when_commit_fails() -> Result<()> {
    let tmp = tempdir()?;
    let before = tmp.path().join("before");
    fs::create_dir(&before)?;
    let store = Store {
        home: tmp.path().into(),
        root: tmp.path().into(),
    };
    let mut moves = crate::recovery::Changes::new(&store)?;
    moves.relocate(&before, &moves.work("archived"))?;
    assert!(moves.finish(Err(anyhow::anyhow!("write failed"))).is_err());
    assert!(before.is_dir());
    Ok(())
}

#[cfg(has_payload)]
#[test]
fn bundled_install_upgrade_rollback_and_last_reference_cleanup() -> Result<()> {
    let (_tmp, app) = sandbox()?;
    let agents = [
        "codex".to_owned(),
        "claude-code".to_owned(),
        "cursor".to_owned(),
    ];
    let history = app.store.home.join("product/.persona-swarm/runs");
    fs::create_dir_all(&history)?;
    fs::write(history.join("private"), "untouched")?;
    let status = app.change(&agents, Action::Install(None))?;
    let json = serde_json::to_value(status)?;
    assert_eq!(json["agents"][0]["state"], "managed");
    for agent in json["agents"].as_array().unwrap() {
        assert_eq!(agent["detected"], false);
    }
    let data = app.store.inventory()?;
    assert_eq!(data.runtimes.len(), 1);
    let python = &data.active["codex"].python;
    let diagnostic: serde_json::Value = serde_json::from_str(&app.diagnose("codex")?)?;
    assert_eq!(diagnostic["ok"], true);
    assert_eq!(diagnostic["native"]["tool"], "unknown");

    app.change(&agents[..1], Action::Install(None))?;
    assert!(app.store.previous("codex").join("SKILL.md").is_file());
    app.change(&agents[..1], Action::Rollback)?;
    app.change(&agents[1..], Action::Uninstall)?;
    assert!(python.is_file());
    assert_eq!(app.store.inventory()?.active.len(), 1);
    let status = serde_json::to_value(app.change(&agents[..1], Action::Uninstall)?)?;
    for agent in status["agents"].as_array().unwrap() {
        assert_eq!(agent["state"], "available");
        assert_eq!(agent["detected"], false);
    }
    assert!(!python.exists());
    assert_eq!(fs::read_to_string(history.join("private"))?, "untouched");
    assert!(app.store.inventory()?.active.is_empty());
    Ok(())
}

#[cfg(has_payload)]
#[test]
fn install_rejects_damage_and_uninstall_protects_local_edits() -> Result<()> {
    let (_tmp, mut app) = sandbox()?;
    let ids = ["codex".into()];
    let path = app.store.skill("codex")?;
    let good = app.package.as_ref().unwrap().meta.skill_sha256.clone();
    app.package.as_mut().unwrap().meta.skill_sha256 = "bad".into();
    assert!(app.change(&ids, Action::Install(None)).is_err());
    assert!(!path.exists());
    app.package.as_mut().unwrap().meta.skill_sha256 = good;
    app.change(&ids, Action::Install(None))?;
    fs::write(path.join("note.md"), "keep")?;
    assert!(app.change(&ids, Action::Uninstall).is_err());
    assert!(app.change(&ids, Action::Install(None)).is_err());
    assert_eq!(fs::read_to_string(path.join("note.md"))?, "keep");
    Ok(())
}

#[cfg(has_payload)]
#[test]
fn existing_interpreter_survives_use_switch_and_restore() -> Result<()> {
    let (_tmp, app) = sandbox()?;
    let ids = ["codex".to_owned()];
    let package = app.package.as_ref().unwrap();
    let external = app.store.home.join("User Python");
    unpack(package.python, &external, package.meta.python_bytes)?;
    let selected = external.join(&package.meta.python);
    let install = || Action::Install(Some(selected.clone()));
    assert!(app
        .change(&ids, Action::Install(Some("python".into())))
        .is_err());
    app.change(&ids, install())?;
    assert!(app.store.inventory()?.runtimes.is_empty());
    let skill = app.store.skill("codex")?;
    let record: serde_json::Value =
        serde_json::from_reader(fs::File::open(skill.join("manager-runtime.json"))?)?;
    assert_eq!(record["bundled"], false);
    assert_eq!(record["python"], serde_json::to_value(&selected)?);
    for product in ["Product one", "โปรเจกต์สอง"] {
        let dir = app.store.home.join(product);
        fs::create_dir(&dir)?;
        let output = std::process::Command::new(&selected)
            .current_dir(&dir)
            .env("PATH", "")
            .env("PYTHONHOME", "wrong")
            .args(["-BEs", "-X", "utf8"])
            .arg(skill.join("scripts/swarm.py"))
            .args(["init", "--project", "."])
            .output()?;
        assert!(
            output.status.success(),
            "{}",
            String::from_utf8_lossy(&output.stderr)
        );
        assert!(dir.join(".persona-swarm/config.yaml").is_file());
        assert!(!dir.join(".persona-swarm/.venv").exists());
    }
    app.diagnose("codex")?;
    app.change(&ids, Action::Install(None))?;
    assert!(app.store.inventory()?.active["codex"].runtime.is_some());
    app.change(&ids, Action::Rollback)?;
    assert_eq!(app.store.inventory()?.active["codex"].python, selected);
    app.change(&ids, Action::Uninstall)?;
    assert!(selected.is_file());
    assert!(app.store.inventory()?.runtimes.is_empty());
    Ok(())
}

#[cfg(has_payload)]
#[test]
#[ignore = "requires MANAGER_TEST_CODEX pointing to a trusted local Codex CLI"]
fn codex_discovery_across_projects() -> Result<()> {
    let codex = std::env::var_os("MANAGER_TEST_CODEX").expect("Set MANAGER_TEST_CODEX");
    let (_tmp, app) = sandbox()?;
    let ids = ["codex".to_owned()];
    app.change(&ids, Action::Install(None))?;
    let python = app.store.inventory()?.active["codex"].python.clone();
    let script =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../tests/codex_discovery.py");
    let result = std::process::Command::new(python)
        .current_dir(&app.store.home)
        .args(["-BEs", "-X", "utf8"])
        .arg(script)
        .arg(codex)
        .status()?;
    assert!(result.success());
    app.change(&ids, Action::Uninstall)?;
    Ok(())
}

#[cfg(has_payload)]
#[test]
fn missing_package_is_structured_and_keeps_the_last_good_copy() -> Result<()> {
    let (_tmp, app) = sandbox()?;
    let ids = ["codex".to_owned()];
    app.change(&ids, Action::Install(None))?;
    let before = app.store.inventory()?.active["codex"].python.clone();
    let package = app.package.as_ref().unwrap();
    let external = app.store.home.join("Incomplete Python");
    unpack(package.python, &external, package.meta.python_bytes)?;
    let python = external.join(&package.meta.python);
    let site = if cfg!(windows) {
        "Lib/site-packages"
    } else {
        "lib/python3.11/site-packages"
    };
    let missing = fs::read_dir(external.join(site))?
        .filter_map(Result::ok)
        .map(|item| item.path())
        .find(|path| {
            path.file_name()
                .unwrap()
                .to_string_lossy()
                .to_lowercase()
                .starts_with("pyyaml-")
        })
        .expect("expected the bundled PyYAML metadata");
    fs::rename(&missing, external.join("held-out"))?;
    let err = app
        .change(&ids, Action::Install(Some(python)))
        .err()
        .expect("missing dependency");
    let failure = super::command_error(err);
    assert_eq!(failure["kind"], "python");
    assert_eq!(failure["packages"], serde_json::json!(["PyYAML==6.0.5"]));
    assert!(failure["detail"].as_str().unwrap().contains("PyYAML"));
    assert_eq!(app.store.inventory()?.active["codex"].python, before);
    assert!(!missing.exists());
    app.diagnose("codex")?;
    Ok(())
}
