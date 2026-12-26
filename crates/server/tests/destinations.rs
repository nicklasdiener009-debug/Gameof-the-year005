//! FF_DESTINATIONS points at the output of world/build_extraction.py --packs-only.
#[path = "common/clocked.rs"]
mod clocked;
mod common;

use common::*;
use ff_api::{Box3, Ground, PlayerCommand, Refusal, Solids};
use ff_base::Pos;
use ff_client_core::{Client, State};
use ff_server::Options;
use ff_terrain::Map;
use std::collections::{BTreeMap, BinaryHeap};
use std::path::PathBuf;
use std::sync::Arc;
use std::time::Duration;

/// Find a route with room to steer around trees and walls. Plan before opening
/// the connections so even a slow route search doesn't interrupt the game.
fn route(map: &Map, from: Pos, to: Pos) -> Vec<Pos> {
    let point = |x, z| map.land().on_ground(x, z);
    let start = (from.x, from.z);
    let mut previous = BTreeMap::from([(start, start)]);
    let mut queue = BinaryHeap::from([(0i64, 0i64, start)]);
    while let Some((_, cost, (x, z))) = queue.pop() {
        let pos = point(x, z);
        // Being within reach on the other side of a wall isn't enough.
        let reach = Box3 {
            low: Pos::new(x.min(to.x) - 200, pos.y.min(to.y) + 1, z.min(to.z) - 200),
            high: Pos::new(x.max(to.x) + 200, pos.y.max(to.y) + 1800, z.max(to.z) + 200),
        };
        let mut clear = pos.distance(to) < 3600;
        if clear {
            map.solids(&reach, &mut |s| clear &= !reach.overlaps(s));
        }
        if clear {
            let mut path = vec![];
            let mut at = (x, z);
            while at != start {
                path.push(point(at.0, at.1));
                at = previous[&at];
            }
            path.reverse();
            return path;
        }
        assert!(previous.len() < 500_000, "no clear route to {to:?}");
        for (dx, dz) in [(0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)] {
            let (a, b) = (x + dx * 1000, z + dz * 1000);
            if previous.contains_key(&(a, b)) || !map.inside(a, b) {
                continue;
            }
            let p = point(a, b);
            if (p.y - pos.y).abs() > 650 || map.land().water(a, b).is_some_and(|w| w - p.y > 900) {
                continue;
            }
            let body =
                Box3 { low: Pos::new(a - 780, p.y + 400, b - 780), high: Pos::new(a + 780, p.y + 1800, b + 780) };
            let mut clear = true;
            map.solids(&body, &mut |s| clear &= !body.overlaps(s));
            if clear {
                previous.insert((a, b), (x, z));
                let next = cost + if dx * dz == 0 { 1000 } else { 1414 };
                queue.push((-next - 2 * p.distance(to) as i64, next, (a, b)));
            }
        }
    }
    panic!("no route to {to:?}");
}

fn follow(s: &mut Stage, path: &[Pos]) {
    let mut next = [0; 2];
    for _ in 0..path.len() * 20 + 120 {
        for (player, i) in s.players.iter_mut().zip(&mut next) {
            let pos = player.client.me().pos;
            while path.get(*i).is_some_and(|p| (p.x - pos.x).abs().max((p.z - pos.z).abs()) < 400) {
                *i += 1;
            }
            let mut axes = (0, 0);
            if let Some(p) = path.get(*i) {
                let (x, z) = (p.x - pos.x, p.z - pos.z);
                let scale = x.abs().max(z.abs());
                axes = ((x * 127 / scale) as i8, (z * 127 / scale) as i8);
            }
            player.client.send(walk(axes.0, axes.1));
        }
        if next == [path.len(); 2] {
            s.run(18);
            return;
        }
        s.frame();
    }
    panic!("stuck at {:?} heading to {:?}", s.players[0].client.me().pos, path.get(next[0]));
}

#[test]
#[ignore = "needs FF_DESTINATIONS with all three 2 km packs"]
fn two_players_bring_loot_home_from_each_destination() {
    let folder = PathBuf::from(std::env::var_os("FF_DESTINATIONS").unwrap());
    let mut content = easy_content();
    for key in ["first_exit", "exit"] {
        content.balance.insert(format!("expedition_{key}_seconds"), 2);
    }
    let mut s = Stage::with("destinations", Duration::ZERO, content).on_the_clock();
    let names = ["abbey", "kings_road", "salt_mine"];
    let maps = names.map(|key| {
        let data = std::fs::read(folder.join(format!("{key}.ffmap"))).unwrap();
        Arc::new(Map::from_pack(&s.content, &data).unwrap())
    });
    let plans = maps.each_ref().map(|map| {
        let places = |kind: &'static str| {
            map.places().iter().filter(move |p| p.kind == kind).map(|p| map.land().on_ground(p.x, p.z))
        };
        let mut at = places("entrance").next().unwrap();
        let spots = &map.blocks().spots;
        let mut chests: Vec<_> = spots
            .iter()
            .filter(|p| p.kind == "chest" && !spots.iter().any(|g| g.kind == "guard" && g.pos.distance(p.pos) < 20_000))
            .map(|p| p.pos)
            .collect();
        chests.sort_by_key(|p| p.distance(at));
        let exit = places("exit").min_by_key(|p| p.distance(chests[1])).unwrap();
        [chests[0], chests[1], exit].map(|goal| {
            let path = route(map, at, goal);
            at = path.last().copied().unwrap_or(at);
            path
        })
    });
    s.server.take().unwrap().stop().unwrap();
    s.start(Options { round_maps: maps.to_vec(), ..open() });
    for name in ["Ada", "Bob"] {
        let address = s.invitation();
        let client = maps.iter().cloned().fold(s.client(&address, name, 0), Client::with_round_land);
        s.players.push(Player { client, notes: vec![] });
    }
    s.until(30, "both at home", |s| s.players.iter().all(|p| !p.client.slots().is_empty()));
    let home = s.players[0].client.world_id().unwrap();
    for (index, map) in maps.iter().enumerate() {
        eprintln!("setting off for {}", names[index]);
        for (who, p) in s.players.iter_mut().enumerate() {
            assert!(p.client.select_destination((index + who) % maps.len()));
            p.client.ready(true);
        }
        s.until(10, "different choices refused", |s| {
            s.players[0].client.party().is_some_and(|p| p.why == Some(Refusal::Invalid {}))
        });
        assert_eq!(s.server().rounds().count(), 0);
        assert!(s.players[1].client.select_destination(index));
        s.players[1].client.ready(true);
        s.until(60, "same map", |s| {
            s.players.iter().all(|p| p.client.round().is_some() && Arc::ptr_eq(p.client.land(), map))
        });
        if index == 2 {
            let listen = s.server().address();
            s.server.take().unwrap().stop().unwrap();
            s.start(Options { listen, round_maps: maps.iter().rev().cloned().collect(), ..open() });
            s.until(30, "disconnected", |s| s.players.iter().any(|p| *p.client.state() != State::Playing));
            s.until(60, "recovered", |s| {
                s.players.iter().all(|p| {
                    *p.client.state() == State::Playing
                        && p.client.round().is_some()
                        && Arc::ptr_eq(p.client.land(), map)
                })
            });
        }
        let mut loot = vec![];
        for (who, path) in plans[index].iter().take(2).enumerate() {
            follow(&mut s, path);
            let p = &s.players[who].client;
            let (entity, item, amount) = p
                .round()
                .unwrap()
                .chests
                .iter()
                .copied()
                // an old drawing is read at home
                .filter(|(_, item, _)| s.content.item(*item).is_some_and(|i| i.id != ff_content::DRAWING))
                .min_by_key(|(id, ..)| map.blocks().spots[id.0 as usize - 1].pos.distance(p.me().pos))
                .unwrap();
            loot.push((item, p.bag().get(&item).copied().unwrap_or(0) + amount));
            s.act(who, PlayerCommand::Take { entity, item, amount });
        }
        follow(&mut s, &plans[index][2]);
        for who in 0..2 {
            s.act(who, PlayerCommand::Exit {});
        }
        s.until(60, "both home with loot", |s| {
            s.server().rounds().count() == 0
                && s.players.iter().zip(&loot).all(|(p, (item, n))| {
                    p.client.world_id() == Some(home)
                        && Arc::ptr_eq(p.client.land(), &s.map)
                        && p.client.bag().get(item) == Some(n)
                })
        });
    }
}
