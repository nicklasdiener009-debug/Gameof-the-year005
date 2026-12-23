//! Game in the wild: deer, boar and hares to hunt with a bow.
//!
//! An animal has a home and wanders around it on a path that depends only on the seed and
//! the step, so it costs nothing while nobody is near. What has to be remembered is who was
//! scared off, who was hit and who is gone for a while.

use ff_base::{wire_struct, Bad, Pos, Reader, Wire, STEPS_PER_SECOND};
use ff_content::Content;
use std::collections::BTreeMap;

/// The kinds, in the order of their numbers. Their numbers are in the balance (`wild_...`).
pub const KINDS: [&str; 3] = ["deer", "boar", "hare"];
/// Which kind the animal with a number is: the numbers go round through this list.
const MIX: [u8; 5] = [0, 0, 1, 2, 2];
/// One leg of a wander: walking for the first part, grazing for the rest.
const LEG: u64 = 10 * STEPS_PER_SECOND;
const WALK: u64 = 6 * STEPS_PER_SECOND;
/// How far from home it wanders, each way.
const ROAM_MM: i64 = 6000;
/// After a flight it stands this long, then walks home.
const CALM: u64 = 8 * STEPS_PER_SECOND;
const HOMEWARD_MM_PER_S: u64 = 1500;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Kind {
    pub hits: u8,
    pub meat: u32,
    pub hide: u32,
    pub run_mm_per_s: u64,
}

#[derive(Clone, PartialEq, Eq, Debug, Default)]
pub struct WildRules {
    pub animals: u16,
    pub kinds: [Option<Kind>; 3],
    pub respawn_steps: u64,
    /// How near somebody may come who stands, walks or runs.
    pub wary_still_mm: u64,
    pub wary_walk_mm: u64,
    pub wary_run_mm: u64,
    pub flee_mm: u64,
}

impl WildRules {
    /// A content without the numbers has no game.
    pub fn new(content: &Content) -> Self {
        let n = |id: &str| content.balance.get(id).map_or(0, |v| (*v).clamp(0, 1_000_000) as u64);
        let kind = |name: &str| {
            let get = |what: &str| n(&format!("wild_{name}_{what}"));
            let hits = get("hits").min(255) as u8;
            (hits > 0).then(|| Kind {
                hits,
                meat: get("meat") as u32,
                hide: get("hide") as u32,
                run_mm_per_s: get("run_mm_per_s").max(1),
            })
        };
        Self {
            animals: n("wild_animals").min(1000) as u16,
            kinds: KINDS.map(kind),
            respawn_steps: n("wild_respawn_seconds") * STEPS_PER_SECOND,
            wary_still_mm: n("wild_wary_still_mm"),
            wary_walk_mm: n("wild_wary_walk_mm"),
            wary_run_mm: n("wild_wary_run_mm"),
            flee_mm: n("wild_flee_mm"),
        }
    }
}

wire_struct! {
    /// A flight, as a way away from where the wander would have it: from `from` to `to`.
    #[derive(Copy)]
    pub struct Scare { pub fx: i32, pub fz: i32, pub tx: i32, pub tz: i32, pub at: u64 }
}

/// What the game did that the world has to act on.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Shot {
    Hit,
    Killed { meat: u32, hide: u32 },
}

/// How one animal is at a step.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Seen {
    pub id: u16,
    pub kind: u8,
    pub x: i32,
    pub z: i32,
    pub fleeing: bool,
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Wild {
    rules: WildRules,
    seed: u64,
    /// Made from the seed and the map, not saved.
    homes: Vec<(i32, i32)>,
    gone: BTreeMap<u16, u64>,
    hurt: BTreeMap<u16, u8>,
    scares: BTreeMap<u16, Scare>,
}

/// A number that looks like chance, the same for the same three.
pub fn mix(a: u64, b: u64, c: u64) -> u64 {
    let mut z = a ^ b.wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ c.wrapping_mul(0xC2B2_AE3D_27D4_EB4F);
    z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    z ^ (z >> 31)
}

fn between(a: (i64, i64), b: (i64, i64), part: u64, whole: u64) -> (i64, i64) {
    let step = |a: i64, b: i64| a + (b - a) * part.min(whole) as i64 / whole.max(1) as i64;
    (step(a.0, b.0), step(a.1, b.1))
}

fn length(x: i64, z: i64) -> u64 {
    Pos::new(0, 0, 0).distance(Pos::new(x as i32, 0, z as i32))
}

impl Wild {
    pub fn new(rules: WildRules, seed: u64, homes: Vec<(i32, i32)>) -> Self {
        Self { rules, seed, homes, gone: BTreeMap::new(), hurt: BTreeMap::new(), scares: BTreeMap::new() }
    }

    pub fn rules(&self) -> &WildRules {
        &self.rules
    }

    pub fn kind(&self, id: u16) -> u8 {
        MIX[usize::from(id) % MIX.len()]
    }

    fn waypoint(&self, id: u16, leg: u64) -> (i64, i64) {
        let r = mix(self.seed, u64::from(id) + 1, leg);
        let span = 2 * ROAM_MM as u64 + 1;
        ((r % span) as i64 - ROAM_MM, ((r >> 32) % span) as i64 - ROAM_MM)
    }

    fn wander(&self, id: u16, step: u64) -> (i64, i64) {
        let t = step + u64::from(id) * 97;
        let (leg, part) = (t / LEG, t % LEG);
        between(self.waypoint(id, leg), self.waypoint(id, leg + 1), part, WALK)
    }

    /// The way off the wander at a step, and whether it is running.
    fn offset(&self, id: u16, step: u64) -> ((i64, i64), bool) {
        let Some(s) = self.scares.get(&id) else { return ((0, 0), false) };
        let (from, to) = ((s.fx.into(), s.fz.into()), (s.tx.into(), s.tz.into()));
        let t = step.saturating_sub(s.at);
        let run = self.run_steps(id, s);
        if t < run {
            return (between(from, to, t, run), true);
        }
        let home = length(to.0, to.1) * STEPS_PER_SECOND / HOMEWARD_MM_PER_S;
        (between(to, (0, 0), t.saturating_sub(run + CALM), home.max(1)), false)
    }

    fn run_steps(&self, id: u16, s: &Scare) -> u64 {
        let speed = self.rules.kinds[usize::from(self.kind(id))].map_or(1, |k| k.run_mm_per_s);
        length(i64::from(s.tx) - i64::from(s.fx), i64::from(s.tz) - i64::from(s.fz)) * STEPS_PER_SECOND / speed
    }

    /// The animal at a step, unless it is gone for now.
    pub fn look(&self, id: u16, step: u64) -> Option<Seen> {
        let home = self.homes.get(usize::from(id))?;
        let kind = self.kind(id);
        self.rules.kinds[usize::from(kind)]?;
        if self.gone.get(&id).is_some_and(|back| step < *back) {
            return None;
        }
        let (w, (o, fleeing)) = (self.wander(id, step), self.offset(id, step));
        let x = (i64::from(home.0) + w.0 + o.0).clamp(i32::MIN.into(), i32::MAX.into()) as i32;
        let z = (i64::from(home.1) + w.1 + o.1).clamp(i32::MIN.into(), i32::MAX.into()) as i32;
        Some(Seen { id, kind, x, z, fleeing })
    }

    pub fn all(&self, step: u64) -> impl Iterator<Item = Seen> + '_ {
        (0..self.homes.len() as u16).filter_map(move |id| self.look(id, step))
    }

    /// Sends an animal away from a place. `inside` says where it may run.
    pub fn scare(&mut self, id: u16, step: u64, away_from: (i32, i32), inside: impl Fn(i32, i32) -> bool) {
        let Some(seen) = self.look(id, step) else { return };
        let (mut dx, mut dz) = (i64::from(seen.x) - i64::from(away_from.0), i64::from(seen.z) - i64::from(away_from.1));
        if (dx, dz) == (0, 0) {
            dx = 1;
        }
        let far = length(dx, dz).max(1) as i64;
        let flee = self.rules.flee_mm as i64;
        let (from, _) = self.offset(id, step);
        // Away if there is land there, else to the side, else it stays.
        let ways = [(dx, dz), (-dz, dx), (dz, -dx)];
        let to = ways.into_iter().find_map(|(x, z)| {
            let (x, z) = (x * flee / far, z * flee / far);
            let land = inside((i64::from(seen.x) + x) as i32, (i64::from(seen.z) + z) as i32);
            land.then_some((from.0 + x, from.1 + z))
        });
        (dx, dz) = to.unwrap_or(from);
        let s = Scare { fx: from.0 as i32, fz: from.1 as i32, tx: dx as i32, tz: dz as i32, at: step };
        self.scares.insert(id, s);
    }

    /// The box of an animal, as an arrow meets it: half its width, and its height.
    pub fn size(kind: u8) -> (i32, i32) {
        match kind {
            0 => (450, 1500),
            1 => (450, 900),
            _ => (200, 450),
        }
    }

    /// An arrow in an animal that is there.
    pub fn hit(&mut self, id: u16, step: u64) -> Option<Shot> {
        let kind = self.rules.kinds[usize::from(self.kind(id))]?;
        self.look(id, step)?;
        let hits = self.hurt.get(&id).copied().unwrap_or(0).saturating_add(1);
        if hits < kind.hits {
            self.hurt.insert(id, hits);
            return Some(Shot::Hit);
        }
        self.hurt.remove(&id);
        self.scares.remove(&id);
        self.gone.insert(id, step + self.rules.respawn_steps);
        Some(Shot::Killed { meat: kind.meat, hide: kind.hide })
    }

    /// Forgets what is over.
    pub fn tidy(&mut self, step: u64) {
        self.gone.retain(|_, back| step < *back);
        let over: Vec<u16> = self
            .scares
            .iter()
            .filter(|(id, s)| {
                let back = length(s.tx.into(), s.tz.into()) * STEPS_PER_SECOND / HOMEWARD_MM_PER_S;
                step >= s.at + self.run_steps(**id, s) + CALM + back
            })
            .map(|(id, _)| *id)
            .collect();
        over.iter().for_each(|id| _ = self.scares.remove(id));
    }

    /// Nothing to remember.
    pub fn is_quiet(&self) -> bool {
        self.gone.is_empty() && self.hurt.is_empty() && self.scares.is_empty()
    }

    pub fn write(&self, out: &mut Vec<u8>) {
        self.gone.put(out);
        self.hurt.put(out);
        self.scares.put(out);
    }

    /// Takes over what a save remembers. Bytes may come from a damaged file.
    pub fn read(mut self, step: u64, r: &mut Reader) -> Result<Self, Bad> {
        self.gone = Wire::get(r)?;
        self.hurt = Wire::get(r)?;
        self.scares = Wire::get(r)?;
        let far = |v: i32| v.unsigned_abs() > 100_000_000;
        if self.scares.values().any(|s| s.at > step || [s.fx, s.fz, s.tx, s.tz].into_iter().any(far)) {
            return Err(Bad::Value);
        }
        // The balance may have fewer animals today than when this was saved.
        let many = self.homes.len();
        self.gone.retain(|id, _| usize::from(*id) < many);
        self.hurt.retain(|id, _| usize::from(*id) < many);
        self.scares.retain(|id, _| usize::from(*id) < many);
        Ok(self)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn wild() -> Wild {
        let kind = Kind { hits: 2, meat: 4, hide: 2, run_mm_per_s: 8000 };
        let rules = WildRules {
            animals: 5,
            kinds: [Some(kind); 3],
            respawn_steps: 600,
            flee_mm: 30_000,
            ..WildRules::default()
        };
        Wild::new(rules, 7, vec![(0, 0); 5])
    }

    #[test]
    fn it_wanders_near_home_without_jumps() {
        let w = wild();
        let mut last = w.look(0, 0).unwrap();
        for step in 1..5000 {
            let now = w.look(0, step).unwrap();
            assert!(now.x.abs() <= ROAM_MM as i32 && now.z.abs() <= ROAM_MM as i32);
            assert!((now.x - last.x).abs() < 100 && (now.z - last.z).abs() < 100, "{step}");
            last = now;
        }
    }

    #[test]
    fn a_scare_sends_it_away_and_it_comes_back() {
        let mut w = wild();
        let before = w.look(0, 100).unwrap();
        w.scare(0, 100, (before.x - 1000, before.z), |_, _| true);
        let mut last = before;
        for step in 101..5000 {
            let now = w.look(0, step).unwrap();
            assert!((now.x - last.x).abs() < 250 && (now.z - last.z).abs() < 250, "{step}");
            last = now;
        }
        assert!(w.look(0, 400).unwrap().x - before.x > 20_000);
        w.tidy(5000);
        assert!(w.is_quiet());
    }

    #[test]
    fn two_arrows_and_it_is_gone_for_a_while() {
        let mut w = wild();
        assert_eq!(w.hit(0, 10), Some(Shot::Hit));
        assert_eq!(w.hit(0, 70), Some(Shot::Killed { meat: 4, hide: 2 }));
        assert_eq!((w.look(0, 71), w.hit(0, 71)), (None, None));
        let mut bytes = vec![];
        w.write(&mut bytes);
        assert_eq!(wild().read(70, &mut Reader::new(&bytes)).unwrap(), w);
        assert!(w.look(0, 670).is_some());
    }
}
