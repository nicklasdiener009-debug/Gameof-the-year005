use ff_api::{DepositId, Ground, SiteId, TeamId};
use ff_base::{Bad, Rng};
use ff_content::Content;
use ff_terrain::Map;
use std::collections::BTreeSet;
use std::path::Path;

fn content() -> Content {
    Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data")).unwrap()
}

fn flat(map: &Map, x: i32, z: i32, around: i32) -> bool {
    let line = || (-around..=around).step_by(500);
    let h = map.height(x, z);
    line().all(|dx| line().all(|dz| map.inside(x + dx, z + dz) && map.height(x + dx, z + dz) == h))
}

#[test]
fn every_first_resource_lies_flat_on_both_sites() {
    let c = content();
    let map = Map::test_map(&c);
    assert_eq!(map.sites(), 2);
    let mut found: [BTreeSet<&str>; 2] = Default::default();
    for (id, d) in map.deposits() {
        assert_eq!(map.deposit(id), Some(d));
        assert_eq!(d.pos.y, map.height(d.pos.x, d.pos.z));
        // The largest machine for them takes 12 x 12 m.
        assert!(flat(&map, d.pos.x, d.pos.z, 7000), "{d:?}");
        let new = found[usize::from(map.site_at(d.pos.x, d.pos.z).0)].insert(&c.resource(d.resource).unwrap().id);
        assert!(new, "twice in one site: {d:?}");
        for (other, e) in map.deposits().filter(|(o, _)| *o != id) {
            assert!(!d.pos.within(e.pos, 25_000), "{id:?} {other:?}");
        }
    }
    let named = ["iron_ore_vein", "copper_ore_vein", "limestone_vein", "clay_vein", "sand_vein", "oak_log_grove"];
    for id in named.iter().chain(&["flax_field", "barley_field"]) {
        assert!(found.iter().all(|f| f.contains(id)), "{id}");
    }
    assert_eq!(found[0], found[1]);
    assert_eq!(map.deposit(DepositId(map.deposits().count() as u16)), None);
}

#[test]
fn teams_start_on_flat_ground_apart_from_each_other() {
    let map = Map::test_map(&content());
    for team in 0..8 {
        let p = map.start(TeamId(team));
        assert!(flat(&map, p.x, p.z, 3000), "{p:?}");
        assert_eq!(p.y, map.height(p.x, p.z));
        assert_eq!(map.site_at(p.x, p.z), SiteId(team % 2));
        assert!((0..team).all(|t| !map.start(TeamId(t)).within(p, 5000)));
        assert!(map.deposits().all(|(_, d)| !d.pos.within(p, 25_000)));
    }
    assert_eq!(map.start(TeamId(u16::MAX)), map.start(TeamId(7)));
}

#[test]
fn heights_run_smoothly_and_every_place_has_one() {
    let map = Map::test_map(&content());
    let (low, high) = map.bounds();
    assert_eq!((high.x - low.x, high.z - low.z), (512_000, 512_000));
    assert!(map.inside(low.x, high.z) && !map.inside(low.x - 1, 0) && !map.inside(0, high.z + 1));
    let mut rng = Rng::new(1, "heights");
    let mut steepest = 0;
    for _ in 0..200_000 {
        let x = low.x + rng.below(512_000) as i32;
        let z = low.z + rng.below(512_000) as i32;
        let h = map.height(x, z);
        for near in [map.height(x + 100, z), map.height(x, z + 100)] {
            assert!((near - h).abs() < 250, "a jump at {x} {z}");
            steepest = steepest.max((near - h).abs());
        }
    }
    assert!(steepest > 110, "no steep hill: {steepest}");
    for (x, z) in [(i32::MIN, i32::MAX), (i32::MAX, i32::MIN), (i32::MIN, 0)] {
        assert!(!map.inside(x, z));
        map.height(x, z);
        assert!(map.site_at(x, z).0 < 2);
    }
}

#[test]
fn packs_come_back() {
    let c = content();
    let map = Map::test_map(&c);
    let pack = map.to_pack(&c);
    assert_eq!(&pack[..6], b"FFMP\x01\x00");
    assert!(pack.len() < 150_000, "{} bytes", pack.len());
    let again = Map::from_pack(&c, &pack).unwrap();
    assert_eq!(again, map);
    assert_eq!(again.to_pack(&c), pack);
    assert_eq!(Map::from_pack(&c, &[pack.clone(), vec![0]].concat()), Err(Bad::Long));

    // Another content with other numbers finds the same resources by their names.
    let mut other = c.clone();
    other.resources.remove(0);
    let used = map.deposits().any(|(_, d)| d.resource.0 == 0);
    assert!(!used, "pick another resource for this test");
    let there = Map::from_pack(&other, &pack).unwrap();
    for (id, d) in map.deposits() {
        let new = there.deposit(id).unwrap();
        assert_eq!(new.pos, d.pos);
        assert_eq!(other.resource(new.resource).unwrap().id, c.resource(d.resource).unwrap().id);
    }
    // And one without them refuses.
    other.resources.clear();
    assert_eq!(Map::from_pack(&other, &pack), Err(Bad::Value));
}

fn use_it(map: &Map, c: &Content, bytes: &[u8]) {
    assert_eq!(map.to_pack(c), bytes, "accepted bytes are the only way to write this map");
    let (low, high) = map.bounds();
    for (x, z) in [(low.x, low.z), (high.x, high.z), (0, 0), (i32::MAX, i32::MIN)] {
        map.height(x, z);
        map.site_at(x, z);
    }
    map.start(TeamId(3));
    assert!(map.deposits().all(|(_, d)| map.inside(d.pos.x, d.pos.z)));
}

#[test]
fn damaged_packs_never_panic() {
    use ff_base::Wire;
    let c = content();
    let mut rng = Rng::new(2, "damage");
    // A tiny map, so that damage also hits what comes after the heights.
    let mut small = b"FFMP\x01\x00".to_vec();
    ((-4000i32, -2000i32), (5u32, 3u32)).put(&mut small);
    (0..15).for_each(|i| (i % 4 - 1i32).put(&mut small));
    vec![(0i32, 0i32), (4000, 0)].put(&mut small);
    vec![(1000i32, 1000i32)].put(&mut small);
    vec![(String::from("clay_vein"), 5i32, 6i32, 100u16), (String::from("sand_vein"), -5, 6, 50)].put(&mut small);
    use_it(&Map::from_pack(&c, &small).unwrap(), &c, &small);
    for n in 0..small.len() {
        assert!(Map::from_pack(&c, &small[..n]).is_err());
    }
    let (mut good, mut bad) = (0, 0);
    for _ in 0..200_000 {
        let mut bytes = small.clone();
        for _ in 0..1 + rng.below(3) {
            let at = rng.below(bytes.len() as u64) as usize;
            bytes[at] = rng.next_u64() as u8;
        }
        match Map::from_pack(&c, &bytes) {
            Ok(map) => {
                use_it(&map, &c, &bytes);
                good += 1;
            }
            Err(_) => bad += 1,
        }
    }
    assert!(good > 1000 && bad > 1000, "{good} {bad}");
    for _ in 0..100_000 {
        let mut bytes = b"FFMP\x01\x00".to_vec();
        bytes.extend((0..rng.below(60)).map(|_| [0, 1, 2, 4, 127, 128, 255][rng.below(7) as usize]));
        if let Ok(map) = Map::from_pack(&c, &bytes) {
            use_it(&map, &c, &bytes);
        }
    }
    // A huge size without the bytes for it is refused before anything is reserved.
    let mut huge = b"FFMP\x01\x00".to_vec();
    ((0i32, 0i32), (10_001u32, 10_001u32)).put(&mut huge);
    assert_eq!(Map::from_pack(&c, &huge), Err(Bad::Short));
}
