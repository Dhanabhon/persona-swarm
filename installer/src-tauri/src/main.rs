#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod manager;
mod payload;
mod store;

use manager::{Action, Manager, Status};
use std::path::PathBuf;

// No webview-supplied agent directories, shell commands or arbitrary URLs.
// Blocking verification, filesystem and Python work runs outside the UI thread.
async fn execute<T: Send + 'static>(
    op: impl FnOnce(Manager<'static>) -> anyhow::Result<T> + Send + 'static,
) -> Result<T, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let manager = Manager {
            store: store::Store::current()?,
            package: payload::embedded()?,
        };
        op(manager)
    })
    .await
    .map_err(|err| err.to_string())?
    .map_err(|err| format!("{err:#}"))
}

#[tauri::command]
async fn status() -> Result<Status, String> {
    execute(|app| app.status()).await
}

#[tauri::command]
async fn install(agents: Vec<String>, python: Option<PathBuf>) -> Result<Status, String> {
    execute(move |app| app.change(&agents, Action::Install(python))).await
}

#[tauri::command]
async fn uninstall(agents: Vec<String>) -> Result<Status, String> {
    execute(move |app| app.change(&agents, Action::Uninstall)).await
}

#[tauri::command]
async fn rollback(agents: Vec<String>) -> Result<Status, String> {
    execute(move |app| app.change(&agents, Action::Rollback)).await
}

#[tauri::command]
async fn diagnose(agent: String) -> Result<String, String> {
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
        .invoke_handler(tauri::generate_handler![
            status, install, uninstall, rollback, diagnose, open_link
        ])
        .run(tauri::generate_context!())
        .expect("Persona Swarm Manager could not start");
}

#[cfg(test)]
mod tests;
