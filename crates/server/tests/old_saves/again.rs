//! A game that is saved and loaded again and again goes on exactly as one that never stops.
//! A server that was killed replays its log on a loaded save, so anything that is not saved
//! but counts would make that replay differ, and the world would not open.

use crate::keep;
use crate::play::{play, Script, HASHES, RELOAD};
use ff_content::Content;
use ff_save::State;

fn hashes(every: u64, script: impl Fn() -> Script) -> Vec<(u64, ff_base::StateHash)> {
    RELOAD.set(every);
    HASHES.with_borrow_mut(Vec::clear);
    let end = script();
    RELOAD.set(0);
    let mut all = HASHES.take();
    all.push((end.game.step(), ff_save::hash_sections(&end.game.sections())));
    all
}

fn same(name: &str, every: u64, script: impl Fn() -> Script) {
    let plain = hashes(0, &script);
    let reloaded = hashes(every, &script);
    let first = plain.iter().zip(&reloaded).find(|(a, b)| a != b);
    assert_eq!(first.map(|(a, _)| a.0), None, "{name}: another world at this step, {} seconds played", plain.len());
    assert_eq!(plain.len(), reloaded.len(), "{name}");
}

#[test]
fn a_restart_changes_nothing() {
    let files = keep::files_of_today();
    let content = || Content::from_files(&files).unwrap();
    same("home", 7, || play(content).0);
    same("expedition", 1, || crate::play::expedition(keep::today()));
    same("wagons", 700, || crate::play::wagons(keep::today()));
    let open = keep::with_open_raids(files.clone());
    same("guests", 7, || crate::play::guests(Content::from_files(&open).unwrap()));
}
