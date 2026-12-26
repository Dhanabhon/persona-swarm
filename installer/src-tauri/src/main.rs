#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod language;
mod manager;
mod payload;
mod recovery;
mod store;

use language::{InitialLanguage, Language, Preferences};
use manager::{Action, Backup, Manager, Status};
use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::path::PathBuf;

fn command_error(err: anyhow::Error) -> Value {
    let detail = format!("{err:#}");
    // A committed cleanup failure may also carry RecoveryRequired context.
    if let Some(paused) = err.downcast_ref::<recovery::CleanupRequired>() {
        return json!({"kind":"cleanup", "detail":detail, "removed":paused.removed});
    }
    let kind = if err.is::<recovery::RecoveryRequired>() {
        Some("recovery")
    } else if err.is::<manager::BackupUnavailable>() {
        Some("backup")
    } else if err.is::<manager::LauncherMismatch>() {
        Some("launcher")
    } else {
        None
    };
    if let Some(kind) = kind {
        return json!({"kind": kind, "detail": detail});
    }
    if let Some(manager::PythonCheck(packages)) = err.downcast_ref() {
        json!({ "kind": "python", "packages": packages, "detail": detail })
    } else {
        Value::String(detail)
    }
}

// No webview-supplied agent directories, shell commands or arbitrary URLs.
// Blocking verification, filesystem and Python work runs outside the UI thread.
async fn execute<T: Send + 'static>(
    op: impl FnOnce(Manager<'static>) -> anyhow::Result<T> + Send + 'static,
) -> Result<T, Value> {
    tauri::async_runtime::spawn_blocking(move || {
        let manager = Manager {
            store: store::Store::current()?,
            package: payload::embedded()?,
        };
        op(manager)
    })
    .await
    .map_err(|err| err.to_string())?
    .map_err(command_error)
}

// Keep these tiny preference commands synchronous. A successful reply means
// the file is already in place even if the next action is Quit.
#[tauri::command]
fn load_language(prefs: tauri::State<'_, Preferences>) -> Result<InitialLanguage, String> {
    store::Store::current()
        .and_then(|store| prefs.load(&store))
        .map_err(|e| e.to_string())
}

#[tauri::command]
fn save_language(
    prefs: tauri::State<'_, Preferences>,
    session: u32,
    revision: u32,
    language: Language,
) -> Result<(), String> {
    store::Store::current()
        .and_then(|store| prefs.save(&store, session, revision, language))
        .map_err(|e| e.to_string())
}

#[tauri::command]
async fn status() -> Result<Status, Value> {
    execute(|app| app.status()).await
}

#[tauri::command]
async fn install(agents: Vec<String>, python: Option<PathBuf>) -> Result<Status, Value> {
    execute(move |app| app.change(&agents, Action::Install(python))).await
}

#[tauri::command]
async fn uninstall(agents: Vec<String>) -> Result<Status, Value> {
    execute(move |app| app.change(&agents, Action::Uninstall)).await
}

#[tauri::command]
async fn rollback(
    agents: Vec<String>,
    expected: BTreeMap<String, Backup>,
    trust: bool,
) -> Result<Status, Value> {
    execute(move |app| app.rollback_reviewed(&agents, &expected, trust)).await
}

#[tauri::command]
async fn diagnose(agent: String) -> Result<String, Value> {
    execute(move |app| app.diagnose(&agent)).await
}

#[tauri::command]
fn open_link(target: String) -> Result<(), String> {
    let url = match target.as_str() {
        "guide-en" => "https://dhanabhon.github.io/persona-swarm/?lang=en#manager",
        "guide-th" => "https://dhanabhon.github.io/persona-swarm/?lang=th#manager",
        "releases" => "https://github.com/Dhanabhon/persona-swarm/releases",
        _ => return Err("Unknown link".into()),
    };
    open::that_detached(url).map_err(|e| e.to_string())
}

fn main() {
    tauri::Builder::default()
        .manage(Preferences::default())
        .invoke_handler(tauri::generate_handler![
            status,
            install,
            uninstall,
            rollback,
            diagnose,
            open_link,
            load_language,
            save_language
        ])
        .run(tauri::generate_context!())
        .expect("Persona Swarm Manager could not start");
}

#[cfg(test)]
mod tests;
