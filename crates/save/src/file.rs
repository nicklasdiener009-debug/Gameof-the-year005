//! One save file: header, section table, sections.

use crate::upgrade::{Upgrades, UPGRADES};
use crate::{hash_sections, Error, Head};
use ff_base::{Section, StateHash};
use std::collections::BTreeSet;
use std::io::Read;

pub const SAVE_VERSION: u16 = 1;
/// The most a save may hold after unpacking, all sections together.
pub const MAX_UNPACKED: u64 = 1 << 30;

/// The largest save file. Sections that can't be packed grow a little.
pub const MAX_FILE: u64 = MAX_UNPACKED + (MAX_UNPACKED >> 4);

const MAGIC: &[u8; 4] = b"FFSV";
pub(crate) const HEADER: usize = 88;
const ENTRY: usize = 40;
const LEVEL: i32 = 3;
/// The packer looks back at most this far (2 to the power of it), so a forged section
/// can't make the unpacker reserve more than 8 MB.
const WINDOW_LOG: u32 = 23;

/// The bytes of a save file. `head.hash` must be `hash_sections(sections)`, as `Head::new`
/// sets it; a file with another hash is refused when loading.
pub fn encode(head: &Head, sections: &[Section]) -> Vec<u8> {
    let packed: Vec<Vec<u8>> = sections
        .iter()
        .map(|s| zstd::bulk::compress(&s.bytes, LEVEL).expect("packing into memory can only fail without memory"))
        .collect();
    let mut table = Vec::with_capacity(sections.len() * ENTRY);
    let mut offset = (HEADER + sections.len() * ENTRY) as u64;
    for (s, p) in sections.iter().zip(&packed) {
        table.extend_from_slice(&s.id.to_le_bytes());
        table.extend_from_slice(&s.instance.to_le_bytes());
        table.extend_from_slice(&s.version.to_le_bytes());
        table.extend_from_slice(&[0; 2]);
        table.extend_from_slice(&crc32fast::hash(p).to_le_bytes());
        table.extend_from_slice(&offset.to_le_bytes());
        table.extend_from_slice(&(p.len() as u64).to_le_bytes());
        table.extend_from_slice(&(s.bytes.len() as u64).to_le_bytes());
        offset += p.len() as u64;
    }
    let mut out = Vec::with_capacity(offset as usize);
    out.extend_from_slice(MAGIC);
    out.extend_from_slice(&SAVE_VERSION.to_le_bytes());
    out.extend_from_slice(&(HEADER as u16).to_le_bytes());
    out.extend_from_slice(&head.step.to_le_bytes());
    out.extend_from_slice(&head.world.to_le_bytes());
    out.extend_from_slice(&head.content);
    out.extend_from_slice(&head.hash.0);
    out.extend_from_slice(&(sections.len() as u32).to_le_bytes());
    out.extend_from_slice(&crc32fast::hash(&table).to_le_bytes());
    out.extend_from_slice(&[0; 4]);
    out.extend_from_slice(&crc32fast::hash(&out).to_le_bytes());
    out.extend_from_slice(&table);
    packed.iter().for_each(|p| out.extend_from_slice(p));
    out
}

/// Whether `decode` would take these back. Asked before a save is written, so that no
/// unreadable save ever replaces a readable one.
pub(crate) fn check_writable(head: &Head, sections: &[Section]) -> Result<(), Error> {
    let bytes = sections.iter().map(|s| s.bytes.len() as u64).sum();
    if bytes > MAX_UNPACKED {
        return Err(Error::TooLarge { bytes, limit: MAX_UNPACKED });
    }
    if !head.step.is_multiple_of(ff_base::STEPS_PER_TICK) {
        return Err(Error::NotAWholeTick { step: head.step });
    }
    only_once(sections.iter().map(|s| (s.id, s.instance)))?;
    sections.iter().try_for_each(|s| UPGRADES.check_version(s))
}

fn only_once(names: impl Iterator<Item = (u32, u32)>) -> Result<(), Error> {
    let mut seen = BTreeSet::new();
    for (id, instance) in names {
        if !seen.insert((id, instance)) {
            return Err(Error::Twice { id, instance });
        }
    }
    Ok(())
}

/// Reads a save file and brings old layouts to today's. `Head::hash` is the hash of the
/// sections as they were stored; after an upgrade the sections have another one.
pub fn decode(bytes: &[u8]) -> Result<(Head, Vec<Section>), Error> {
    decode_with(bytes, &UPGRADES, MAX_UNPACKED)
}

/// Reads the header and checks every checksum, without unpacking anything.
pub(crate) fn check(bytes: &[u8]) -> Result<Head, Error> {
    Ok(parse(bytes, UPGRADES.file_version(), MAX_UNPACKED)?.1)
}

/// The step of a save whose first bytes these are. The rest isn't looked at.
pub(crate) fn step_of(start: &[u8]) -> Option<u64> {
    let whole = start.len() >= HEADER && start.starts_with(MAGIC);
    let good = whole && crc32fast::hash(&start[..HEADER - 4]).to_le_bytes() == start[HEADER - 4..HEADER];
    good.then(|| u64::from_le_bytes(array(start, 8)))
}

struct Entry<'a> {
    section: Section,
    stored: &'a [u8],
    crc: u32,
    at: u64,
    unpacked: u64,
}

pub(crate) fn array<const N: usize>(bytes: &[u8], at: usize) -> [u8; N] {
    let mut a = [0; N];
    a.copy_from_slice(&bytes[at..at + N]);
    a
}

/// The file version, the head, and the sections with good checksums, still packed.
fn parse(bytes: &[u8], known: u16, limit: u64) -> Result<(u16, Head, Vec<Entry<'_>>), Error> {
    let u16_at = |at| u16::from_le_bytes(array(bytes, at));
    let u32_at = |at| u32::from_le_bytes(array(bytes, at));
    let u64_at = |at| u64::from_le_bytes(array(bytes, at));

    if !bytes.starts_with(MAGIC) {
        return Err(Error::NotOurs { what: "save file" });
    }
    if bytes.len() < HEADER {
        return Err(Error::CutOff { what: "header" });
    }
    // In every version the last 4 bytes of the header are its checksum. So a save of a
    // later version can be told from a damaged one.
    let (version, header) = (u16_at(4), usize::from(u16_at(6)));
    if header < HEADER || header > bytes.len() || u32_at(header - 4) != crc32fast::hash(&bytes[..header - 4]) {
        return Err(Error::Damaged { what: "header", at: 0 });
    }
    if version > known {
        return Err(Error::Newer { what: "the save".into(), found: version, known });
    }
    if version == 0 || header != HEADER || u32_at(80) != 0 {
        return Err(Error::Damaged { what: "header", at: 4 });
    }
    let head =
        Head { step: u64_at(8), world: u64_at(16), content: array(bytes, 24), hash: StateHash(array(bytes, 56)) };

    // The table. It can't be larger than the file, so a forged count reserves nothing.
    let table_end = HEADER as u64 + u64::from(u32_at(72)) * ENTRY as u64;
    if table_end > bytes.len() as u64 {
        return Err(Error::CutOff { what: "section table" });
    }
    let table = &bytes[HEADER..table_end as usize];
    if crc32fast::hash(table) != u32_at(76) {
        return Err(Error::Damaged { what: "section table", at: HEADER as u64 });
    }
    let mut entries = Vec::with_capacity(table.len() / ENTRY);
    let (mut next, mut total) = (table_end, 0u64);
    for at in (HEADER..table_end as usize).step_by(ENTRY) {
        let (flags, offset, stored, unpacked) = (u16_at(at + 10), u64_at(at + 16), u64_at(at + 24), u64_at(at + 32));
        // One right after the other, so no byte of the file is outside every checksum.
        if flags != 0 || offset != next {
            return Err(Error::Damaged { what: "section table", at: at as u64 });
        }
        next = offset.saturating_add(stored);
        if next > bytes.len() as u64 {
            return Err(Error::CutOff { what: "sections" });
        }
        total = total.saturating_add(unpacked);
        entries.push(Entry {
            section: Section { id: u32_at(at), instance: u32_at(at + 4), version: u16_at(at + 8), bytes: Vec::new() },
            stored: &bytes[offset as usize..next as usize],
            crc: u32_at(at + 12),
            at: offset,
            unpacked,
        });
    }
    if next != bytes.len() as u64 {
        return Err(Error::Damaged { what: "end of the file", at: next });
    }
    if total > limit {
        return Err(Error::TooLarge { bytes: total, limit });
    }
    only_once(entries.iter().map(|e| (e.section.id, e.section.instance)))?;
    if let Some(e) = entries.iter().find(|e| crc32fast::hash(e.stored) != e.crc) {
        return Err(Error::Damaged { what: "section", at: e.at });
    }
    Ok((version, head, entries))
}

/// The order of the checks matters: nothing is unpacked before its checksum is good, and
/// nothing is upgraded before the hash over everything is good.
pub(crate) fn decode_with(bytes: &[u8], upgrades: &Upgrades, limit: u64) -> Result<(Head, Vec<Section>), Error> {
    let (version, mut head, entries) = parse(bytes, upgrades.file_version(), limit)?;
    let mut sections = Vec::with_capacity(entries.len());
    for Entry { mut section, stored, at, unpacked, .. } in entries {
        section.bytes = unpack(stored, unpacked).ok_or(Error::Damaged { what: "packed section", at })?;
        sections.push(section);
    }
    let found = hash_sections(&sections);
    if found != head.hash {
        return Err(Error::WrongHash { stated: head.hash, found });
    }
    upgrades.apply(version, &mut head, &mut sections)?;
    Ok((head, sections))
}

/// Exactly `length` bytes or nothing. Memory grows with what really arrives, and reading
/// stops one byte after the stated length.
fn unpack(stored: &[u8], length: u64) -> Option<Vec<u8>> {
    let mut unpacker = zstd::stream::read::Decoder::with_buffer(stored).ok()?;
    unpacker.window_log_max(WINDOW_LOG).ok()?;
    let mut out = Vec::new();
    unpacker.take(length + 1).read_to_end(&mut out).ok()?;
    (out.len() as u64 == length).then_some(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// With numbers that the real world never uses, or its upgrades would change these.
    fn section(id: u32, bytes: Vec<u8>) -> Section {
        Section { id: 1000 + id, instance: 0, version: 1, bytes }
    }

    /// Changes the table of a good save and repairs every checksum over it.
    fn forge(sections: &[Section], change: impl Fn(&mut Vec<u8>)) -> Result<(Head, Vec<Section>), Error> {
        let mut file = encode(&Head::new(0, 1, [0; 32], sections), sections);
        change(&mut file);
        let end = HEADER + ENTRY * sections.len();
        let table = crc32fast::hash(&file[HEADER..end]).to_le_bytes();
        file[76..80].copy_from_slice(&table);
        let header = crc32fast::hash(&file[..84]).to_le_bytes();
        file[84..88].copy_from_slice(&header);
        decode(&file)
    }

    fn set(at: usize, value: u64) -> impl Fn(&mut Vec<u8>) {
        move |file| file[at..at + 8].copy_from_slice(&value.to_le_bytes())
    }

    #[test]
    fn forged_lengths_are_refused_with_good_checksums() {
        let zeros = [section(1, vec![0; 10_000_000]), section(2, vec![5; 9])];
        assert!(forge(&zeros, |_| ()).is_ok());
        let unpacked = HEADER + 32;
        for lie in [0, 5, 9_999_999, 10_000_001, MAX_UNPACKED - 9] {
            assert!(matches!(forge(&zeros, set(unpacked, lie)), Err(Error::Damaged { .. })), "{lie}");
        }
        for lie in [MAX_UNPACKED - 8, u64::MAX] {
            assert!(matches!(forge(&zeros, set(unpacked, lie)), Err(Error::TooLarge { .. })), "{lie}");
        }
    }

    #[test]
    fn sections_must_follow_each_other() {
        let two = [section(1, vec![1; 50]), section(2, vec![2; 50])];
        let start = (HEADER + 2 * ENTRY) as u64;
        for (at, value) in [
            (HEADER + 16, start + 1),
            (HEADER + 16, u64::MAX),
            (HEADER + ENTRY + 16, start),
            (HEADER + 24, 1),
            (HEADER + ENTRY + 24, 1),
            (HEADER + ENTRY + 24, u64::MAX),
        ] {
            assert!(forge(&two, set(at, value)).is_err(), "{at} {value}");
        }
        assert!(matches!(forge(&two, |f| f.push(0)), Err(Error::Damaged { what: "end of the file", .. })));
        assert!(forge(&two, |f| f[HEADER + 10] = 1).is_err(), "flags");
        assert!(forge(&two, |f| f[80] = 1).is_err(), "the zero field");
        assert!(matches!(forge(&two, |f| f[HEADER + ENTRY] = f[HEADER]), Err(Error::Twice { .. })));
        assert!(matches!(forge(&two, |f| f[72] = 200), Err(Error::CutOff { .. })));
    }

    /// One file for every file version ever released. Its sections are the stand-in's, so
    /// the upgrades of real sections are left out.
    #[test]
    fn every_released_file_version_loads() {
        let only_files = Upgrades { sections: &[], ..UPGRADES };
        let mut count = 0;
        for file in std::fs::read_dir("../../tests/saves/container").unwrap() {
            let path = file.unwrap().path();
            let read = decode_with(&std::fs::read(&path).unwrap(), &only_files, MAX_UNPACKED);
            let (head, sections) = read.unwrap_or_else(|e| panic!("{path:?}: {e}"));
            assert_eq!((head.step, head.world, head.content), (600, crate::common::WORLD, crate::common::CONTENT));
            let mut world = crate::common::Toy::load(head, sections).unwrap();
            assert_eq!((world.step, world.applied), (600, 200));
            crate::State::advance(&mut world);
            count += 1;
        }
        assert_eq!(count, usize::from(SAVE_VERSION));
    }

    /// "abc" as zstd 0.7 packed it, long before the format was fixed in 1.0.
    #[test]
    fn formats_from_before_zstd_1_are_not_read() {
        let old = [0x27, 0xb5, 0x2f, 0xfd, 0x20, 3, 0x40, 0, 3, b'a', b'b', b'c', 0xc0, 0, 0];
        assert_eq!(unpack(&old, 3), None);
    }

    #[test]
    fn a_later_version_is_not_called_damaged() {
        assert!(matches!(forge(&[], |f| f[4] = 2), Err(Error::Newer { found: 2, known: 1, .. })));
        assert!(matches!(forge(&[], |f| f[4] = 0), Err(Error::Damaged { .. })));
    }

    #[test]
    fn what_could_not_be_read_back_is_not_written() {
        let ok = [section(1, vec![])];
        assert!(check_writable(&Head::new(3, 1, [0; 32], &ok), &ok).is_ok());
        assert!(check_writable(&Head::new(4, 1, [0; 32], &ok), &ok).is_err());
        let twice = [section(1, vec![]), section(1, vec![])];
        assert!(check_writable(&Head::new(3, 1, [0; 32], &twice), &twice).is_err());
        let newer = [Section { version: 2, ..section(1, vec![]) }];
        assert!(check_writable(&Head::new(3, 1, [0; 32], &newer), &newer).is_err());
    }
}
