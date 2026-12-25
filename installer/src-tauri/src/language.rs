//! A small per-account preference independent of skill ownership and the installer lock.
use crate::store::{check_directory, exists, Store};
use anyhow::{ensure, Context, Result};
use serde::{Deserialize, Serialize};
use std::{fs, sync::Mutex};
use tempfile::NamedTempFile;

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
pub enum Language {
    En,
    Th,
}

#[derive(Serialize)]
pub struct InitialLanguage {
    session: u32,
    language: Option<Language>,
}

#[derive(Default)]
struct Order {
    session: u32,
    revision: u32,
}

#[derive(Default)]
pub struct Preferences(Mutex<Order>);

impl Preferences {
    // The Manager has one webview. A reload starts a new sequence and invalidates
    // late requests from its predecessor, even if the process stayed alive.
    pub fn load(&self, store: &Store) -> Result<InitialLanguage> {
        let mut order = self
            .0
            .lock()
            .map_err(|_| anyhow::anyhow!("Language lock failed"))?;
        order.session += 1;
        order.revision = 0;
        Ok(InitialLanguage {
            session: order.session,
            language: read(store).ok().flatten(),
        })
    }

    pub fn save(
        &self,
        store: &Store,
        session: u32,
        revision: u32,
        language: Language,
    ) -> Result<()> {
        let mut order = self
            .0
            .lock()
            .map_err(|_| anyhow::anyhow!("Language lock failed"))?;
        ensure!(
            session != 0 && session == order.session && revision > order.revision,
            "Stale language request"
        );
        // A failed newer write still supersedes delayed earlier clicks.
        order.revision = revision;
        check_directory(&store.root)?;
        fs::create_dir_all(&store.root)?;
        let path = store.root.join("language.json");
        ensure!(
            !exists(&path)? || path.is_file(),
            "Expected a language file"
        );
        let mut file = NamedTempFile::new_in(&store.root)?;
        serde_json::to_writer(&mut file, &language)?;
        file.as_file().sync_all()?;
        file.persist(path).context("Unable to store language")?;
        Ok(())
    }
}

fn read(store: &Store) -> Result<Option<Language>> {
    check_directory(&store.root)?;
    let path = store.root.join("language.json");
    if !exists(&path)? || !path.is_file() || path.metadata()?.len() > 64 {
        return Ok(None);
    }
    Ok(Some(serde_json::from_slice(&fs::read(path)?)?))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn store(home: &std::path::Path) -> Store {
        Store {
            home: home.into(),
            root: home.join("ทดสอบ Manager"),
        }
    }

    #[test]
    fn language_survives_immediate_restart_and_does_not_touch_inventory() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let store = store(tmp.path());
        let mut expected = None;
        for language in [Language::Th, Language::En, Language::Th] {
            let preferences = Preferences::default();
            let start = preferences.load(&store)?;
            assert_eq!(start.language, expected);
            if expected.is_none() {
                assert!(!store.root.exists());
            }
            preferences.save(&store, start.session, 1, language)?;
            expected = Some(language);
        }
        assert_eq!(Preferences::default().load(&store)?.language, expected);
        assert_eq!(fs::read_dir(store.root)?.count(), 1);
        Ok(())
    }

    #[test]
    fn delayed_click_and_reload_cannot_revert_a_newer_choice() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let store = store(tmp.path());
        let prefs = Preferences::default();
        let first = prefs.load(&store)?.session;
        prefs.save(&store, first, 2, Language::Th)?;
        assert!(prefs.save(&store, first, 1, Language::En).is_err());
        let reloaded = prefs.load(&store)?;
        assert_eq!(reloaded.language, Some(Language::Th));
        prefs.save(&store, reloaded.session, 1, Language::En)?;
        assert!(prefs.save(&store, first, 3, Language::Th).is_err());
        assert_eq!(read(&store)?, Some(Language::En));
        Ok(())
    }

    #[test]
    fn invalid_preferences_are_ignored_until_explicit_selection() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let store = store(tmp.path());
        let _install = store.lock()?;
        let path = store.root.join("language.json");
        fs::write(&path, b"\"invalid\"")?;
        let prefs = Preferences::default();
        let start = prefs.load(&store)?;
        assert_eq!(start.language, None);
        assert_eq!(fs::read(&path)?, b"\"invalid\"");
        prefs.save(&store, start.session, 1, Language::Th)?;
        assert_eq!(fs::read(path)?, b"\"th\"");
        Ok(())
    }

    #[test]
    fn failed_save_keeps_unowned_data_and_allows_retry() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let store = store(tmp.path());
        let path = store.root.join("language.json");
        fs::create_dir_all(&path)?;
        let prefs = Preferences::default();
        let session = prefs.load(&store)?.session;
        assert!(prefs.save(&store, session, 2, Language::En).is_err());
        assert!(path.is_dir());
        fs::remove_dir(path)?;
        assert!(prefs.save(&store, session, 1, Language::Th).is_err());
        prefs.save(&store, session, 3, Language::En)?;
        assert_eq!(read(&store)?, Some(Language::En));
        Ok(())
    }

    #[cfg(unix)]
    #[test]
    fn language_file_links_are_neither_followed_nor_replaced() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let store = store(tmp.path());
        fs::create_dir(&store.root)?;
        let other = tmp.path().join("other.json");
        fs::write(&other, b"\"th\"")?;
        let path = store.root.join("language.json");
        std::os::unix::fs::symlink(&other, &path)?;
        let prefs = Preferences::default();
        let start = prefs.load(&store)?;
        assert_eq!(start.language, None);
        assert!(prefs.save(&store, start.session, 1, Language::En).is_err());
        assert!(path.is_symlink());
        assert_eq!(fs::read(other)?, b"\"th\"");
        Ok(())
    }
}
