//! The made-up map for tests and first play.

use crate::{Blocks, Land, Map, Pack, PackDeposit, Place, Site, Spot, TILE_MM};
use ff_base::{isqrt, sin, Pos, UNIT};
use ff_content::{Content, MachineKind, ResourceId};

const M: i32 = 1000;
/// 512 m from edge to edge, with the middle of the world in its middle.
const TILES: i32 = 4;
const HALF: i32 = TILES * TILE_MM / 2;
/// The middles of the two sites: the border runs along x = 0.
const SITES: [(i32, i32); 2] = [(-128 * M, 0), (128 * M, 0)];
/// Between the ore places. A place is flat up to `FLAT` from its middle, and the hills
/// begin at half the spacing, so neighbours never disturb each other.
const SPACING: i32 = 40 * M;
const FLAT: i32 = 14 * M;

/// A flat place in the hills.
struct Pad {
    middle: (i32, i32),
    flat: i32,
    end: i32,
}

/// What the machines of the first stage dig out or harvest, if it belongs to that stage.
fn resources(content: &Content) -> Vec<ResourceId> {
    let Some(stage) = content.find_stage("settlement") else { return vec![] };
    let mut all: Vec<ResourceId> = content
        .machines
        .iter()
        .filter(|m| m.stage == stage && m.kind == MachineKind::Extractor)
        .flat_map(|m| m.extracts.iter().copied())
        .filter(|r| content.resource(*r).and_then(|r| content.item(r.item)).is_some_and(|i| i.stage == stage))
        .collect();
    all.sort_unstable();
    all.dedup();
    // Of the later stages, what pipes start from, so that first play can try them. At the end,
    // so that the places before them stay where they are.
    all.extend(["water_spring", "rock_oil_seep"].into_iter().filter_map(|id| content.find_resource(id)));
    all
}

/// Rows of five, in turn north and south of the start place, which stays free.
fn ore_offset(i: usize) -> Option<(i32, i32)> {
    let (row, column) = ((i / 5) as i32, (i % 5) as i32);
    let z = (60 * M) + (row / 2) * SPACING;
    let x = (column - 2) * SPACING;
    (z + SPACING / 2 <= HALF).then_some((x, if row % 2 == 0 { z } else { -z }))
}

fn away(x: i32, z: i32, from: (i32, i32)) -> i32 {
    let (dx, dz) = (i64::from(x - from.0), i64::from(z - from.1));
    isqrt((dx * dx + dz * dz) as u128) as i32
}

/// A wave of `high` millimetres with one swing in `long` millimetres.
fn wave(at: i32, long: i32, high: i32) -> i32 {
    let angle = (i64::from(at) * 65536 / i64::from(long)).rem_euclid(65536) as u16;
    (i64::from(sin(angle)) * i64::from(high) / i64::from(UNIT)) as i32
}

fn hills(x: i32, z: i32) -> i32 {
    let gentle = wave(x + z / 3, 170 * M, 3 * M) + wave(z - x / 4, 130 * M, 2 * M);
    // One steep hill at the southern edge between the sites: 40 m up over 30 m, too
    // steep to walk, with a flat top 5 m around its middle.
    let rise = (35 * M - away(x, z, (0, -200 * M))).clamp(0, 30 * M);
    gentle + rise * 4 / 3
}

pub fn test_map(content: &Content) -> Map {
    let mut pads: Vec<Pad> = SITES.iter().map(|&middle| Pad { middle, flat: 28 * M, end: 40 * M }).collect();
    let mut ore = Vec::new();
    for (number, site) in (0u16..).zip(SITES) {
        for (i, resource) in resources(content).into_iter().enumerate() {
            let Some((x, z)) = ore_offset(i) else { break };
            let middle = (site.0 + x, site.1 + z);
            pads.push(Pad { middle, flat: FLAT, end: SPACING / 2 });
            ore.push((number, middle, resource));
        }
    }

    let height = |x: i32, z: i32| {
        let hill = hills(x, z);
        let Some((pad, far)) = pads.iter().map(|p| (p, away(x, z, p.middle))).find(|(p, far)| *far < p.end) else {
            return hill;
        };
        let flat = hills(pad.middle.0, pad.middle.1);
        let part = i64::from((far - pad.flat).max(0));
        flat + (i64::from(hill - flat) * part / i64::from(pad.end - pad.flat)) as i32
    };
    let mut pack = Pack::bare(Land::made_up(TILES as usize, |x, z| height(x, z) / 10));
    pack.site_kinds = vec!["start".into()];
    pack.sites = (0..).zip(SITES).map(|(i, (x, z))| site(i, x, z)).collect();
    pack.starts = vec![0, 1];
    // North of the border between the sites, clear of every ore place.
    pack.places = vec![Place { kind: "town".into(), x: 0, z: 200 * M }];
    for (site, (x, z), resource) in ore {
        let Some(resource) = content.resource(resource) else { continue };
        let Some(&first) = resource.purity_pct.first() else { continue };
        let purity_pct = if resource.purity_pct.contains(&100) { 100 } else { first };
        let number = pack.resources.iter().position(|r| *r == resource.id).unwrap_or_else(|| {
            pack.resources.push(resource.id.clone());
            pack.resources.len() - 1
        });
        pack.deposits.push(PackDeposit { resource: number as u16, purity_pct, site, x, z });
    }
    // A chest to take from, away from both sites.
    let at = Pos::new(0, hills(0, -100 * M) / 10 * 10, -100 * M);
    let spot = Spot { kind: "cache".into(), place: "ruin_0".into(), tier: 1, pos: at };
    pack.blocks = Blocks::new(vec![], vec![], vec![spot]).expect("one spot on the land");
    Map::new(content, pack).expect("the resources are from this content")
}

fn site(i: u16, x: i32, z: i32) -> Site {
    Site { id: format!("test_{i}"), kind: 0, region: 0, x, z, radius_m: 128 }
}
