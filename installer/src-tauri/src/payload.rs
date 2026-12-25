//! A version-matched payload embedded in the binary, independent of any mount point.
use anyhow::{ensure, Context, Result};
use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::fs::{self, File};
use std::io::{self, Cursor, Read};
use std::path::{Component, Path, PathBuf};
use walkdir::WalkDir;

mod cache;
pub use cache::{isolate_bytecode, matches_installation};

fn hex(bytes: &[u8]) -> String {
    use std::fmt::Write;
    let mut result = String::with_capacity(bytes.len() * 2);
    for byte in bytes {
        write!(&mut result, "{byte:02x}").unwrap();
    }
    result
}

#[derive(Deserialize)]
pub struct Manifest {
    pub version: String,
    pub target: String,
    pub python: String,
    pub python_sha256: String,
    pub skill_sha256: String,
    pub python_bytes: u64,
    pub skill_bytes: u64,
}
pub struct Payload<'a> {
    pub meta: Manifest,
    pub python: &'a [u8],
    pub skill: &'a [u8],
}
pub const TARGET: &str = env!("MANAGER_TARGET");
pub const VERSION: &str = env!("CARGO_PKG_VERSION");

pub fn embedded() -> Result<Option<Payload<'static>>> {
    #[cfg(has_payload)]
    {
        let payload = Payload {
            meta: serde_json::from_str(include_str!("../resources/payload.json"))?,
            python: include_bytes!("../resources/python.zip"),
            skill: include_bytes!("../resources/skill.zip"),
        };
        payload.validate()?;
        Ok(Some(payload))
    }
    #[cfg(not(has_payload))]
    Ok(None)
}

impl Payload<'_> {
    pub fn validate(&self) -> Result<()> {
        let meta = &self.meta;
        ensure!(
            meta.version == VERSION && meta.target == TARGET,
            "Wrong package version or platform"
        );
        safe_relative(&meta.python)?;
        for (bytes, expected) in [
            (self.python, &meta.python_sha256),
            (self.skill, &meta.skill_sha256),
        ] {
            ensure!(
                hex(&Sha256::digest(bytes)) == *expected,
                "Package checksum failed"
            );
        }
        Ok(())
    }
}

fn safe_relative(name: &str) -> Result<()> {
    ensure!(
        !name.is_empty()
            && !name.contains(['\\', ':', '\0'])
            && Path::new(name)
                .components()
                .all(|c| matches!(c, Component::Normal(_))),
        "Invalid package path: {name}"
    );
    Ok(())
}

pub fn unpack(bytes: &[u8], destination: &Path, expected_size: u64) -> Result<()> {
    fs::create_dir(destination)?;
    let mut zip = zip::ZipArchive::new(Cursor::new(bytes))?;
    let mut remaining = expected_size;
    for i in 0..zip.len() {
        let mut entry = zip.by_index(i)?;
        safe_relative(entry.name())?;
        let dest = destination.join(entry.enclosed_name().context("Invalid ZIP entry")?);
        ensure!(!entry.is_symlink(), "Links are not allowed in the package");
        if entry.is_dir() {
            fs::create_dir_all(dest)?;
            continue;
        }
        ensure!(entry.is_file(), "Unsupported archive entry");
        fs::create_dir_all(dest.parent().context("Invalid entry name")?)?;
        let mut file = File::create_new(&dest)?;
        let size = entry.size();
        remaining = remaining
            .checked_sub(size)
            .context("Unexpected package size")?;
        ensure!(
            io::copy(&mut entry.by_ref().take(size + 1), &mut file)? == size,
            "Unexpected size"
        );
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let mode = if entry.unix_mode().unwrap_or_default() & 0o111 != 0 {
                0o755
            } else {
                0o644
            };
            file.set_permissions(fs::Permissions::from_mode(mode))?;
        }
    }
    ensure!(remaining == 0, "Incomplete package");
    Ok(())
}

pub fn is_link(meta: &fs::Metadata) -> bool {
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        meta.file_attributes() & 0x400 != 0
    }
    #[cfg(not(windows))]
    meta.is_symlink()
}

// Cover names, byte lengths, empty folders and contents including the marker.
pub fn fingerprint(root: &Path) -> Result<String> {
    hash_tree(root, None)
}

fn hash_tree(root: &Path, mut caches: Option<&mut Vec<PathBuf>>) -> Result<String> {
    let mut digest = Sha256::new();
    let mut tree = WalkDir::new(root)
        .follow_root_links(false)
        .sort_by_file_name()
        .into_iter();
    while let Some(entry) = tree.next() {
        let entry = entry?;
        let path = entry.path();
        let meta = fs::symlink_metadata(path)?;
        ensure!(
            !is_link(&meta) && (meta.is_file() || meta.is_dir()),
            "Unsupported file or link at {}",
            path.display()
        );
        if let Some(ref mut candidates) = caches {
            if entry.depth() > 0
                && meta.is_dir()
                && entry.file_name() == "__pycache__"
                && cache::generated(path)?
            {
                candidates.push(path.to_owned());
                tree.skip_current_dir();
                continue;
            }
        }
        let name = path
            .strip_prefix(root)?
            .to_str()
            .context("Non-UTF-8 path")?;
        digest.update((name.len() as u64).to_le_bytes());
        digest.update(name.as_bytes());
        digest.update([u8::from(meta.is_file())]);
        if meta.is_file() {
            digest.update(meta.len().to_le_bytes());
            let mut file = File::open(path)?;
            let mut buffer = [0; 32768];
            loop {
                let n = file.read(&mut buffer)?;
                if n == 0 {
                    break;
                }
                digest.update(&buffer[..n]);
            }
        }
    }
    Ok(hex(&digest.finalize()))
}
