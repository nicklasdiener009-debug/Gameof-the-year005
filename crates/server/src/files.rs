//! Files of the server beside the saves: its identity, which only it may read.

use crate::server::say;
use ff_base::hash32;
use ff_net::Identity;
use std::fs::{self, OpenOptions};
use std::hash::{BuildHasher, RandomState};
use std::io::Write;
use std::path::Path;
use std::time::{SystemTime, UNIX_EPOCH};

const IDENTITY: &str = "identity";

/// Different for every world that is ever made. It is no secret.
pub fn new_world_id(seed: u64) -> u64 {
    let now = SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| d.as_nanos());
    let mut bytes = now.to_le_bytes().to_vec();
    bytes.extend(seed.to_le_bytes());
    bytes.extend(std::process::id().to_le_bytes());
    let mut short = [0; 8];
    short.copy_from_slice(&hash32(&bytes)[..8]);
    u64::from_le_bytes(short)
}

#[cfg(unix)]
fn private(path: &Path, mode: u32) -> std::io::Result<()> {
    use std::os::unix::fs::PermissionsExt;
    fs::set_permissions(path, fs::Permissions::from_mode(mode))
}

/// On Windows a folder of the user is readable for that user only.
#[cfg(not(unix))]
fn private(_: &Path, _: u32) -> std::io::Result<()> {
    Ok(())
}

/// From outside the game, for secrets. Each hasher of the standard library starts with
/// random keys of the system.
pub fn random() -> u64 {
    let mut bytes = Vec::new();
    (0..4).for_each(|n| bytes.extend(RandomState::new().hash_one(n).to_le_bytes()));
    let mut short = [0; 8];
    short.copy_from_slice(&hash32(&bytes)[..8]);
    u64::from_le_bytes(short)
}

/// Makes the folder of a new world, readable for nobody else.
pub fn make_private(folder: &Path) -> Result<(), String> {
    let done = fs::create_dir_all(folder).and_then(|()| private(folder, 0o700));
    done.map_err(|e| format!("{}: {e}", folder.display()))
}

/// A secret that only this server may read, written whole or not at all.
pub fn write_private(path: &Path, bytes: &[u8]) -> std::io::Result<()> {
    let half = path.with_extension("tmp");
    let _ = fs::remove_file(&half);
    let mut how = OpenOptions::new();
    how.write(true).create_new(true);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut how, 0o600);
    let mut file = how.open(&half)?;
    file.write_all(bytes).and_then(|()| file.sync_all())?;
    drop(file);
    fs::rename(&half, path)
}

/// Reads the identity of this server, or makes one at the first start. Players know the
/// server by it, so a damaged one is an error and never replaced in silence.
pub fn identity(folder: &Path) -> Result<Identity, String> {
    let path = folder.join(IDENTITY);
    let wrong = |e: std::io::Error| format!("{}: {e}", path.display());
    match fs::read(&path) {
        Ok(bytes) => {
            private(&path, 0o600).map_err(wrong)?;
            Identity::from_secret_bytes(&bytes).map_err(|e| format!("{}: {e}", path.display()))
        }
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => {
            let new = Identity::new().map_err(wrong)?;
            // Under another name first, so that a crash never leaves half an identity.
            let half = folder.join("identity.tmp");
            let _ = fs::remove_file(&half);
            let mut how = OpenOptions::new();
            how.write(true).create_new(true);
            #[cfg(unix)]
            std::os::unix::fs::OpenOptionsExt::mode(&mut how, 0o600);
            let mut file = how.open(&half).map_err(wrong)?;
            file.write_all(&new.to_secret_bytes()).and_then(|()| file.sync_all()).map_err(wrong)?;
            drop(file);
            fs::rename(&half, &path).map_err(wrong)?;
            say("made a new identity for this server");
            Ok(new)
        }
        Err(e) => Err(wrong(e)),
    }
}
