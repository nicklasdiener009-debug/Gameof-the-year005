//! Bringing old saves to today's layout, one version at a time.
//!
//! A section's layout changed: raise its version where it is written, and add one function
//! to its list here. The file itself changed (sections split, joined, renamed): raise
//! `SAVE_VERSION` and add one function to `file`. Nothing here is ever deleted or edited.

use crate::{Error, Head};
use ff_base::{Bad, Section, Wire};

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

/// Everything ever released.
pub(crate) const UPGRADES: Upgrades = Upgrades { file: &[], sections: &[(9, &[no_key_part_lies])] };

/// Section 9, the raids, ends since version 2 with where key parts lie. Before, none could.
fn no_key_part_lies(old: &[u8]) -> Result<Vec<u8>, Bad> {
    let mut new = old.to_vec();
    std::collections::BTreeMap::<u64, ff_base::Pos>::new().put(&mut new);
    Ok(new)
}

impl Upgrades {
    pub fn file_version(&self) -> u16 {
        self.file.len() as u16 + 1
    }

    fn steps(&self, id: u32) -> &'static [SectionStep] {
        self.sections.iter().find(|(i, _)| *i == id).map_or(&[], |(_, steps)| steps)
    }

    /// Refuses a section version that this build could not read back.
    pub fn check_version(&self, s: &Section) -> Result<(), Error> {
        let known = self.steps(s.id).len() as u16 + 1;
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
    use crate::file::decode_with;
    use crate::{encode, hash_sections};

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
