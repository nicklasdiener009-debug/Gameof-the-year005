//! Bringing old saves to today's layout, one version at a time.
//!
//! A section's layout changed: raise its version where it is written, and add one function
//! to its list here. The file itself changed (sections split, joined, renamed): raise
//! `SAVE_VERSION` and add one function to `file`. Nothing here is ever deleted or edited.

use crate::{Error, Head};
use ff_base::{Bad, Reader, Section, Wire};
use std::collections::BTreeMap;

/// From one version of a section's bytes to the next.
pub(crate) type SectionStep = fn(&[u8]) -> Result<Vec<u8>, Bad>;
/// From one version of the whole file to the next. It sees sections in the versions they
/// were stored with, because it runs before their own steps.
pub(crate) type FileStep = fn(&mut Head, &mut Vec<Section>) -> Result<(), Error>;

pub(crate) struct Upgrades {
    /// The first entry leads from version 1 to version 2, and so on.
    pub file: &'static [FileStep],
    /// For a section id: the first entry leads from version 1 to version 2, and so on.
    pub sections: &'static [(u32, &'static [SectionStep])],
}

/// Everything ever released. The numbers of the sections
/// stand in `crates/world/src/state.rs` and `crates/server/src/game.rs`.
pub(crate) const UPGRADES: Upgrades = Upgrades {
    file: &[],
    sections: &[
        (7, &[nobody_called_or_aboard, no_bloodlines]),
        (8, &[no_trade_offers, no_waits_or_liquids]),
        (9, &[no_key_part_lies, no_wall_stores_or_hearts]),
        (14, &[no_guards]),
        (29, &[no_flights]),
        // For the test below: a number that no world has, so that recovery itself is tested
        // with a raised version.
        #[cfg(test)]
        (tests::RAISED, &[|b| Ok([b, &[7]].concat())]),
    ],
};

/// The version of this section that `decode` brings old ones to. Whoever writes the section
/// must write exactly this version.
pub fn section_version(id: u32) -> u16 {
    UPGRADES.section_version(id)
}

/// Section 7, horses and hand carts, ends since version 2 with the horses that were called and
/// with who rides along on a cart: none of either.
fn nobody_called_or_aboard(old: &[u8]) -> Result<Vec<u8>, Bad> {
    Ok([old, &[0, 0]].concat())
}

/// Since version 3 it also ends with what sets bred horses apart: none, as none was bred.
fn no_bloodlines(old: &[u8]) -> Result<Vec<u8>, Bad> {
    Ok([old, &[0]].concat())
}

/// Section 9, the raids, ends since version 2 with where key parts lie: an empty list, as none
/// could before.
fn no_key_part_lies(old: &[u8]) -> Result<Vec<u8>, Bad> {
    Ok([old, &[0]].concat())
}

/// Since version 3 it also ends with the wall stores and the machines that hold a hollow heart:
/// none of either, so walls start weak as new ones do.
fn no_wall_stores_or_hearts(old: &[u8]) -> Result<Vec<u8>, Bad> {
    Ok([old, &[0, 0]].concat())
}

/// Section 14, the round, ends since version 2 with the guards that stand: none, as there were none.
fn no_guards(old: &[u8]) -> Result<Vec<u8>, Bad> {
    Ok([old, &[0]].concat())
}

/// Section 29, the wild game, holds since version 2 where a flight goes on the map, not how far
/// off the animal's wander. Flights of before are forgotten: the animals are back at once.
fn no_flights(old: &[u8]) -> Result<Vec<u8>, Bad> {
    let mut r = Reader::new(old);
    let gone = <BTreeMap<u16, u64> as Wire>::get(&mut r)?;
    let hurt = <BTreeMap<u16, u8> as Wire>::get(&mut r)?;
    let mut new = Vec::new();
    gone.put(&mut new);
    hurt.put(&mut new);
    BTreeMap::<u16, u8>::new().put(&mut new);
    Ok(new)
}

/// Section 8, the horse carts, ends since version 2 with trade offers and what teams agreed
/// to: two empty lists, as there was no trade before.
fn no_trade_offers(old: &[u8]) -> Result<Vec<u8>, Bad> {
    Ok([old, &[0, 0]].concat())
}

/// Since version 3 it also ends with how long carts wait at some stops and the liquid in wagons
/// and barges: the usual time everywhere, and empty tanks.
fn no_waits_or_liquids(old: &[u8]) -> Result<Vec<u8>, Bad> {
    Ok([old, &[0, 0]].concat())
}

impl Upgrades {
    pub fn file_version(&self) -> u16 {
        self.file.len() as u16 + 1
    }

    fn steps(&self, id: u32) -> &'static [SectionStep] {
        self.sections.iter().find(|(i, _)| *i == id).map_or(&[], |(_, steps)| steps)
    }

    fn section_version(&self, id: u32) -> u16 {
        self.steps(id).len() as u16 + 1
    }

    /// Refuses a section version that this build could not read back.
    pub fn check_version(&self, s: &Section) -> Result<(), Error> {
        let known = self.section_version(s.id);
        if s.version == 0 {
            return Err(Error::Upgrade { id: s.id, instance: s.instance, from: 0, why: Bad::Value });
        }
        if s.version > known {
            let what = format!("section {}/{}", s.id, s.instance);
            return Err(Error::Newer { what, found: s.version, known });
        }
        Ok(())
    }

    pub fn apply(&self, version: u16, head: &mut Head, sections: &mut Vec<Section>) -> Result<(), Error> {
        for step in &self.file[usize::from(version) - 1..] {
            step(head, sections)?;
        }
        for s in sections {
            self.check_version(s)?;
            for step in &self.steps(s.id)[usize::from(s.version) - 1..] {
                let wrong = |why| Error::Upgrade { id: s.id, instance: s.instance, from: s.version, why };
                s.bytes = step(&s.bytes).map_err(wrong)?;
                s.version += 1;
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::common::{Toy, BUILD, CONTENT};
    use crate::file::decode_with;
    use crate::sim::Sim;
    use crate::store::recover_on;
    use crate::{encode, hash_sections, Recovery, State, Store};
    use ff_base::Wire;
    use std::sync::Arc;

    pub const RAISED: u32 = 2000;

    /// A world with one more section. The old build wrote it in version 1, today's build
    /// writes version 2 and reads nothing else.
    struct Raised {
        toy: Toy,
        old_build: bool,
    }

    impl State for Raised {
        fn step(&self) -> u64 {
            self.toy.step
        }
        fn sections(&self) -> Vec<Section> {
            let (version, bytes) = if self.old_build { (1, vec![5]) } else { (2, vec![5, 7]) };
            [self.toy.sections(), vec![section(RAISED, version, bytes)]].concat()
        }
        fn apply(&mut self, command: &[u8]) {
            self.toy.apply(command);
        }
        fn advance(&mut self) {
            self.toy.advance();
        }
    }

    /// As the server does it: the old build stops in good order, the new one opens the same
    /// folder, plays, saves and opens it again.
    #[test]
    fn a_world_goes_on_with_a_raised_section() {
        let disk: Arc<Sim> = Arc::new(Sim::new());
        let mut old = Raised { toy: Toy::new(2, 5), old_build: true };
        let head = |s: &Raised| Head::new(s.step(), 1, CONTENT, &s.sections());
        let mut store = Store::create_on(disk.clone(), BUILD, &head(&old), &old.sections()).unwrap();
        old.toy.apply(&[3]);
        store.command(0, 1, &[3]).unwrap();
        (0..3).for_each(|_| old.advance());
        store.begin_save(head(&old), old.sections()).unwrap();
        store.finish(3, head(&old).hash).unwrap();

        let make = |head: Head, mut sections: Vec<Section>| match sections.pop() {
            Some(s) if s == section(RAISED, 2, vec![5, 7]) => {
                Toy::load(head, sections).map(|toy| Raised { toy, old_build: false })
            }
            _ => Err(Bad::Value),
        };
        for start in 0..2 {
            let r = recover_on(disk.clone(), &Recovery::new([1; 20], CONTENT), make).unwrap();
            assert!(r.report().refused.is_empty() && r.report().differs.is_none(), "{:?}", r.report());
            let (mut new, mut store) = r.start().unwrap();
            assert_eq!(new.toy, old.toy, "start {start}");
            for world in [&mut old, &mut new] {
                (0..3).for_each(|_| world.advance());
            }
            store.begin_save(head(&new), new.sections()).unwrap();
            store.finish(new.step(), head(&new).hash).unwrap();
        }
        assert_eq!((section_version(RAISED), section_version(RAISED + 1)), (2, 1));
    }

    // An invented history. Section 1 was a u8, then a u32, then a u32 with a name.
    // Section 9 was called 8 in file version 1.
    const HISTORY: Upgrades = Upgrades {
        file: &[|_, sections| {
            sections.iter_mut().filter(|s| s.id == 8).for_each(|s| s.id = 9);
            Ok(())
        }],
        sections: &[
            (
                1,
                &[
                    |b| Ok(u32::from(u8::from_bytes(b)?).to_bytes()),
                    |b| Ok((u32::from_bytes(b)?, String::from("?")).to_bytes()),
                ],
            ),
            (9, &[|b| Ok([b, &[7]].concat())]),
        ],
    };

    fn section(id: u32, version: u16, bytes: Vec<u8>) -> Section {
        Section { id, instance: 0, version, bytes }
    }

    fn file(sections: &[Section]) -> Vec<u8> {
        encode(&Head::new(3, 1, [0; 32], sections), sections)
    }

    #[test]
    fn old_sections_and_files_are_brought_forward_step_by_step() {
        for (version, bytes) in [(1, 5u8.to_bytes()), (2, 5u32.to_bytes())] {
            let old = [section(1, version, bytes), section(8, 1, vec![1]), section(3, 1, vec![4])];
            let (head, new) = decode_with(&file(&old), &HISTORY, u64::MAX).unwrap();
            let name = (5u32, String::from("?")).to_bytes();
            assert_eq!(new, [section(1, 3, name), section(9, 2, vec![1, 7]), section(3, 1, vec![4])]);
            assert_eq!(head.hash, hash_sections(&old), "the head keeps the hash of the file");
        }
    }

    #[test]
    fn newer_or_unreadable_sections_are_refused() {
        let newer = file(&[section(1, 4, vec![])]);
        assert!(matches!(decode_with(&newer, &HISTORY, 99), Err(Error::Newer { found: 4, known: 3, .. })));
        let bad = file(&[section(1, 1, vec![128])]);
        assert!(matches!(decode_with(&bad, &HISTORY, 99), Err(Error::Upgrade { from: 1, .. })));
        assert!(decode_with(&file(&[section(1, 0, vec![])]), &HISTORY, 99).is_err());
    }

    #[test]
    fn the_hash_is_checked_before_anything_is_upgraded() {
        let old = [section(1, 1, vec![128])]; // the upgrade would fail
        let mut head = Head::new(3, 1, [0; 32], &old);
        head.hash.0[0] ^= 1;
        assert!(matches!(decode_with(&encode(&head, &old), &HISTORY, 99), Err(Error::WrongHash { .. })));
    }

    #[test]
    fn todays_table_fits_todays_version() {
        assert_eq!(UPGRADES.file_version(), crate::SAVE_VERSION);
    }
}
