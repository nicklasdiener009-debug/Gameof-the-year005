use crate::*;
use ff_api::{PlayerId, Refusal, TripId};
use ff_base::{Pos, Reader, Rng, Wire, TICKS_PER_SECOND};
use ff_content::{Content, ItemId};
use std::collections::BTreeMap;
use std::path::Path;
use std::sync::OnceLock;

const S: u64 = TICKS_PER_SECOND;
const START: u64 = 1000;

fn content() -> &'static Content {
    static C: OnceLock<Content> = OnceLock::new();
    C.get_or_init(|| Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data")).unwrap())
}
fn rules() -> &'static Rules {
    static R: OnceLock<Rules> = OnceLock::new();
    R.get_or_init(|| Rules::read(content()).unwrap())
}
fn item(id: &str) -> ItemId {
    content().find_item(id).unwrap()
}
fn trip(counter: u32) -> TripId {
    TripId { home: 7, epoch: 1, counter }
}
fn p(n: u32) -> PlayerId {
    PlayerId(n)
}
fn goods(list: &[(ItemId, u32)]) -> Goods {
    list.iter().copied().collect()
}
fn plus(goods: &mut Goods, item: ItemId, n: u32) {
    *goods.entry(item).or_default() += n;
}
fn minus(goods: &mut Goods, item: ItemId, n: u32) {
    let left = goods.get(&item).copied().unwrap_or(0).checked_sub(n).expect("nobody gives what they don't have");
    if left == 0 {
        goods.remove(&item);
    } else {
        goods.insert(item, left);
    }
}

/// The bags of a world. Each holds at most this many pieces.
#[derive(Clone, Default, PartialEq, Debug)]
struct Held(BTreeMap<PlayerId, Goods>);
const ROOM: u32 = 500;

impl Bags for Held {
    fn all(&self, player: PlayerId) -> Goods {
        self.0.get(&player).cloned().unwrap_or_default()
    }
    fn has_room(&self, player: PlayerId, _: ItemId, amount: u32) -> bool {
        self.0.get(&player).is_some_and(|g| g.values().sum::<u32>() + amount <= ROOM)
    }
}

/// The world of a round: the crate, and the bags that it moves.
#[derive(Clone, PartialEq, Debug)]
struct Host {
    round: Round,
    bags: Held,
    now: u64,
    epoch: u32,
}

impl Host {
    fn new(size: Size) -> Self {
        Self { round: Round::new(rules(), START, size), bags: Held::default(), now: START, epoch: 1 }
    }
    fn arrive(&mut self, group: &[(u32, u32, Goods)]) -> Result<(), Refusal> {
        let make =
            |(player, t, g): &(u32, u32, Goods)| Arrival { player: p(*player), trip: trip(*t), goods: g.clone() };
        let group: Vec<Arrival> = group.iter().map(make).collect();
        self.round.arrive(rules(), self.now, &group)?;
        group.into_iter().for_each(|a| drop(self.bags.0.insert(a.player, a.goods)));
        Ok(())
    }
    fn stash(&mut self, player: PlayerId, item: ItemId, n: u32) -> Result<(), Refusal> {
        self.round.stash(rules(), content(), self.now, player, item, n, &self.bags)?;
        minus(self.bags.0.get_mut(&player).unwrap(), item, n);
        Ok(())
    }
    fn unstash(&mut self, player: PlayerId, item: ItemId, n: u32) -> Result<(), Refusal> {
        self.round.unstash(self.now, player, item, n, &self.bags)?;
        plus(self.bags.0.get_mut(&player).unwrap(), item, n);
        Ok(())
    }
    fn drop(&mut self, player: PlayerId, item: ItemId, n: u32) -> Result<(), Refusal> {
        self.round.drop(self.now, player, item, n, Pos::default(), &self.bags)?;
        minus(self.bags.0.get_mut(&player).unwrap(), item, n);
        Ok(())
    }
    fn take(&mut self, player: PlayerId, pile: PileId) -> Result<bool, Refusal> {
        let got = self.round.take(self.now, self.epoch, player, pile, &self.bags)?;
        let at_once = got.is_some();
        self.carry_out(got);
        Ok(at_once)
    }
    fn answer(&mut self, number: u64, yes: bool) {
        let got = self.round.answer(self.now, number, yes, &self.bags);
        self.carry_out(got);
    }
    fn die(&mut self, player: PlayerId) {
        let lost = self.round.died(player, Pos::default(), &self.bags);
        self.carry_out(lost);
    }
    fn run(&mut self, ticks: u64) {
        for _ in 0..ticks {
            self.now += 1;
            let out = self.round.tick(rules(), self.now, &self.bags, &|_| Pos::default());
            self.carry_out(out);
        }
    }
    fn carry_out(&mut self, out: impl IntoIterator<Item = Outcome>) {
        for o in out {
            match o {
                Outcome::Got { player, item, amount } => plus(self.bags.0.get_mut(&player).unwrap(), item, amount),
                Outcome::GotOut { player, .. } | Outcome::Lost { player, .. } => {
                    self.bags.0.remove(&player).unwrap();
                }
            }
        }
    }
    fn piles(&self) -> Vec<(PileId, ItemId, u32, Option<TripId>)> {
        self.round.piles().map(|(id, p)| (id, p.item, p.amount, p.of)).collect()
    }
    fn home(&self, t: u32) -> Option<Goods> {
        match self.round.to_settle().find(|(id, _)| *id == trip(t))?.1 {
            Settle::Close { home } => Some(home.clone()),
            Settle::Cancel {} => None,
        }
    }
    /// Everything that is in this world.
    fn inside(&self) -> Goods {
        let mut sum = Goods::new();
        let bags = self.bags.0.values();
        let pockets = self.bags.0.keys().filter_map(|p| self.round.pocket(*p));
        for (item, n) in bags.chain(pockets).flatten() {
            plus(&mut sum, *item, *n);
        }
        self.round.piles().for_each(|(_, p)| plus(&mut sum, p.item, p.amount));
        sum
    }
    fn saved(&self) -> Vec<u8> {
        let mut bytes = vec![];
        self.round.write(&mut bytes);
        bytes
    }
}

#[test]
fn out_alive_with_everything() {
    let (rope, plank) = (item("rope"), item("plank"));
    let mut h = Host::new(Size::Solo {});
    h.arrive(&[(1, 1, goods(&[(rope, 10)]))]).unwrap();
    plus(h.bags.0.get_mut(&p(1)).unwrap(), plank, 50); // from a crate
    h.stash(p(1), plank, 20).unwrap();
    assert_eq!(h.round.start_leaving(rules(), h.now, p(1)), Err(Refusal::NotPossibleHere {}), "still shut");
    h.run(rules().first_exit);
    h.round.start_leaving(rules(), h.now, p(1)).unwrap();
    h.run(rules().exit - 1);
    h.round.hit(h.now, p(1));
    h.run(5);
    assert_eq!(h.home(1), None, "the hit broke it off");
    h.round.start_leaving(rules(), h.now, p(1)).unwrap();
    h.run(rules().exit);
    assert_eq!(h.home(1), Some(goods(&[(rope, 10), (plank, 50)])));
    assert!(h.inside().is_empty());
    assert_eq!(h.arrive(&[(1, 1, Goods::new())]), Err(Refusal::NotPossibleHere {}));
}

#[test]
fn only_the_pocket_survives_death() {
    let (rope, plank) = (item("rope"), item("plank"));
    let mut h = Host::new(Size::Duo {});
    h.arrive(&[(1, 1, goods(&[(rope, 10)])), (2, 2, Goods::new())]).unwrap();
    assert!(h.round.same_group(p(1), p(2)) && !h.round.same_group(p(1), p(3)));
    plus(h.bags.0.get_mut(&p(1)).unwrap(), plank, 5);
    h.stash(p(1), rope, 3).unwrap();
    h.round.hit(h.now, p(1));
    assert_eq!(h.stash(p(1), plank, 1), Err(Refusal::Busy {}), "not in the middle of a fight");
    h.die(p(1));
    assert_eq!(h.home(1), Some(goods(&[(rope, 3)])));
    let left = h.piles();
    assert_eq!(left.iter().map(|(_, i, n, _)| (*i, *n)).collect::<Goods>(), goods(&[(rope, 7), (plank, 5)]));
    // Nobody gets it before the ledger has closed the trip, then it is anybody's.
    assert_eq!(h.take(p(2), left[0].0), Err(Refusal::Busy {}));
    h.round.settled(trip(1));
    assert_eq!(h.take(p(2), left[0].0), Ok(true));
    // The dead don't come back, not in this round, and not on a new trip either.
    assert_eq!(h.arrive(&[(1, 1, Goods::new())]), Err(Refusal::Busy {}));
    assert_eq!(h.arrive(&[(1, 3, Goods::new())]), Err(Refusal::Busy {}));
}

#[test]
fn the_pocket_is_small_and_no_place_for_key_parts() {
    let (rope, heart) = (item("rope"), item("workshop_heart"));
    let stack = content().item(rope).unwrap().stack;
    let mut h = Host::new(Size::Solo {});
    h.arrive(&[(1, 1, goods(&[(rope, 3 * stack), (heart, 1)]))]).unwrap();
    assert_eq!(h.stash(p(1), heart, 1), Err(Refusal::NotPossibleHere {}));
    assert_eq!(h.stash(p(1), rope, 2 * stack + 1), Err(Refusal::NoRoom {}));
    h.stash(p(1), rope, 2 * stack).unwrap();
    assert_eq!(h.stash(p(1), rope, 1), Err(Refusal::NoRoom {}));
    assert_eq!(h.stash(p(1), item("plank"), 1), Err(Refusal::NotEnoughItems {}));
    h.unstash(p(1), rope, 1).unwrap();
    h.stash(p(1), rope, 1).unwrap();
}

#[test]
fn a_gift_waits_for_the_ledger() {
    let rope = item("rope");
    let mut h = Host::new(Size::Duo {});
    h.arrive(&[(1, 1, goods(&[(rope, 10)])), (2, 2, Goods::new())]).unwrap();
    plus(h.bags.0.get_mut(&p(1)).unwrap(), rope, 4); // found
    h.drop(p(1), rope, 6).unwrap();
    // The four that were found went first.
    let [found, brought] = h.piles()[..] else { panic!() };
    assert_eq!((found.2, found.3, brought.2, brought.3), (4, None, 2, Some(trip(1))));
    assert_eq!(h.take(p(2), found.0), Ok(true));
    assert_eq!(h.take(p(2), brought.0), Ok(false), "the ledger is asked");
    assert_eq!(h.take(p(1), brought.0), Err(Refusal::Busy {}));
    let ask = *h.round.to_ask().unwrap();
    assert_eq!((ask.from, ask.to, ask.amount), (trip(1), trip(2), 2));
    h.answer(ask.number, false);
    assert_eq!(h.bags.all(p(2)), goods(&[(rope, 4)]));
    assert_eq!(h.take(p(2), brought.0), Ok(false));
    let ask = *h.round.to_ask().unwrap();
    h.answer(ask.number, true);
    h.answer(ask.number, true);
    assert_eq!(h.bags.all(p(2)), goods(&[(rope, 6)]));
    // Now it is theirs: dropped again, the first owner has to ask.
    h.drop(p(2), rope, 6).unwrap();
    assert_eq!(h.piles().iter().map(|x| (x.2, x.3)).collect::<Vec<_>>(), [(4, None), (2, Some(trip(2)))]);
}

/// One who asks for a lot must not keep the others waiting.
#[test]
fn everybody_waits_for_one_answer_only() {
    let (rope, plank) = (item("rope"), item("plank"));
    let mut h = Host::new(Size::Duo {});
    h.arrive(&[(1, 1, goods(&[(rope, 5), (plank, 5)])), (2, 2, Goods::new())]).unwrap();
    h.drop(p(1), rope, 5).unwrap();
    h.drop(p(1), plank, 5).unwrap();
    h.run(rules().first_exit);
    h.round.start_leaving(rules(), h.now, p(2)).unwrap();
    assert_eq!(h.take(p(2), h.piles()[0].0), Ok(false));
    h.run(rules().exit);
    assert_eq!(h.home(2), None, "reaching for something begins the exit anew");
    assert_eq!(h.take(p(2), h.piles()[1].0), Err(Refusal::Busy {}));
    // Sent again after a restart it is still the same question.
    let before = *h.round.to_ask().unwrap();
    h.epoch = 2;
    assert_eq!(h.round.to_ask(), Some(&before));
}

#[test]
fn gate_counts_reservations_and_everyone_who_entered() {
    let mut h = Host::new(Size::Duo {});
    let r = rules();
    let last = START + r.arrive;
    assert!(h.round.fits(r, last, 1, 0));
    assert!(!h.round.fits(r, last + 1, 1, 0));
    assert!(!h.round.fits(r, START, 3, 0));
    h.arrive(&[(1, 1, Goods::new()), (2, 2, Goods::new())]).unwrap();
    h.die(p(1));
    assert!(h.round.fits(r, last, 2, r.most_players - 4));
    assert!(!h.round.fits(r, last, 2, r.most_players - 3));
}

#[test]
fn who_comes_in() {
    let mut h = Host::new(Size::Duo {});
    let no = Goods::new;
    assert_eq!(h.arrive(&[]), Err(Refusal::Invalid {}));
    assert_eq!(h.arrive(&[(1, 1, no()), (1, 2, no())]), Err(Refusal::Invalid {}));
    assert_eq!(h.arrive(&[(1, 1, no()), (2, 1, no())]), Err(Refusal::Invalid {}));
    assert_eq!(h.arrive(&[(1, 1, no()), (2, 2, no()), (3, 3, no())]), Err(Refusal::NoRoom {}));
    h.round.turn_away(trip(9)).unwrap();
    h.round.turn_away(trip(9)).unwrap();
    assert_eq!(h.arrive(&[(9, 9, no())]), Err(Refusal::Busy {}), "turned away is turned away");
    for n in 0..rules().most_players as u32 {
        h.arrive(&[(n, n + 20, no())]).unwrap();
    }
    assert_eq!(h.round.turn_away(trip(20)), Err(Refusal::Busy {}), "is inside");
    assert_eq!(h.arrive(&[(99, 99, no())]), Err(Refusal::NoRoom {}));
    let mut late = Host::new(Size::Solo {});
    late.run(rules().arrive + 1);
    assert_eq!(late.arrive(&[(1, 1, no())]), Err(Refusal::NotPossibleHere {}));
}

#[test]
fn the_end_and_lost_connections() {
    let rope = item("rope");
    let mut h = Host::new(Size::Squad {});
    let bag = || goods(&[(rope, 5)]);
    h.arrive(&[(1, 1, bag()), (2, 2, bag()), (3, 3, bag())]).unwrap();
    h.stash(p(3), rope, 1).unwrap();
    h.round.disconnected(h.now, p(1));
    h.round.disconnected(h.now, p(2));
    assert_eq!(h.drop(p(1), rope, 1), Err(Refusal::NotInGame {}));
    h.run(rules().body_stays - 1);
    h.round.connected(p(2));
    h.run(1);
    assert_eq!((h.home(1), h.home(2)), (Some(Goods::new()), None), "one came back in time");
    h.run(rules().length - rules().body_stays - rules().exit);
    h.round.start_leaving(rules(), h.now, p(2)).unwrap(); // a moment too late
    assert!(!h.round.is_done(h.now));
    h.run(rules().exit);
    assert_eq!((h.home(2), h.home(3)), (Some(Goods::new()), Some(goods(&[(rope, 1)]))));
    for n in 1..4 {
        assert!(!h.round.is_done(h.now));
        h.round.settled(trip(n));
    }
    assert!(h.round.is_done(h.now));
}

/// The ledger as `docs/plan/INTERFACES.md` describes it.
#[derive(Default)]
struct Ledger {
    lines: BTreeMap<TripId, (Goods, Line)>,
    last: Option<((u32, u64), bool)>,
}
#[derive(Clone, PartialEq, Debug)]
enum Line {
    Open,
    Closed(Goods),
    Cancelled,
    Void,
}

impl Ledger {
    fn hand_over(&mut self, h: &HandOver) -> Option<bool> {
        let name = (h.epoch, h.number);
        match self.last {
            Some((n, answer)) if n == name => return Some(answer),
            Some((n, _)) if n > name => return None,
            _ => {}
        }
        let open = |t| self.lines.get(t).is_some_and(|l| l.1 == Line::Open);
        let yes = open(&h.from) && open(&h.to);
        if yes {
            minus(&mut self.lines.get_mut(&h.from).unwrap().0, h.item, h.amount);
            plus(&mut self.lines.get_mut(&h.to).unwrap().0, h.item, h.amount);
        }
        self.last = Some((name, yes));
        Some(yes)
    }
    fn settle(&mut self, t: TripId, how: &Settle) {
        let line = &mut self.lines.get_mut(&t).unwrap().1;
        let new = match how {
            Settle::Close { home } => Line::Closed(home.clone()),
            Settle::Cancel {} => Line::Cancelled,
        };
        if *line == Line::Open {
            *line = new;
        } else {
            assert_eq!(*line, new, "a line never changes again");
        }
    }
    fn home(&self) -> Goods {
        let mut sum = Goods::new();
        for (brought, line) in self.lines.values() {
            let back = match line {
                Line::Open => continue,
                Line::Closed(home) => home,
                Line::Cancelled | Line::Void => brought,
            };
            back.iter().for_each(|(i, n)| plus(&mut sum, *i, *n));
        }
        sum
    }
}

/// Whole rounds of players who do anything at all, on lines that lose and repeat messages,
/// with saves in between. In the end nothing has appeared or vanished. And if the host is
/// lost at any moment, no item comes home twice.
#[test]
fn nothing_is_copied_or_lost() {
    let items = [item("rope"), item("plank"), item("nail"), item("workshop_heart")];
    let (mut gifts, mut outs, mut voids) = (0, 0, 0);
    for seed in 0..300 {
        let mut rng = Rng::new(seed, "round");
        let mut roll = |n: u64| rng.below(n) as u32;
        let mut h = Host::new(Size::Squad {});
        let mut ledger = Ledger::default();
        // Everything there ever was: brought or found.
        let mut all = Goods::new();
        for group in 0..3 {
            let mut members = vec![];
            for n in group * 4..group * 4 + 1 + roll(4) {
                let g: Goods = (0..roll(4)).map(|_| (items[roll(4) as usize], 1 + roll(60))).collect();
                g.iter().for_each(|(i, n)| plus(&mut all, *i, *n));
                ledger.lines.insert(trip(n), (g.clone(), Line::Open));
                members.push((n, n, g));
            }
            if roll(6) == 0 {
                members.iter().for_each(|m| h.round.turn_away(trip(m.1)).unwrap());
            } else {
                h.arrive(&members).unwrap();
            }
        }
        while !h.round.is_done(h.now) {
            for _ in 0..6 {
                let (player, item, n) = (p(roll(12)), items[roll(4) as usize], roll(40));
                let before = h.clone();
                let done = match roll(16) {
                    0 | 1 if h.bags.has_room(player, item, n) && n > 0 && h.now < START + rules().length => {
                        plus(h.bags.0.get_mut(&player).unwrap(), item, n); // from a crate
                        plus(&mut all, item, n);
                        Ok(())
                    }
                    2..=5 => h.drop(player, item, n),
                    6..=10 => match h.piles().get(roll(8) as usize) {
                        Some(pile) => h.take(player, pile.0).map(|_| ()),
                        None => Ok(()),
                    },
                    11 => h.stash(player, item, n),
                    12 => h.unstash(player, item, n),
                    13 => h.round.start_leaving(rules(), h.now, player),
                    14 if roll(12) == 0 => {
                        h.die(player);
                        Ok(())
                    }
                    15 if roll(3) == 0 => {
                        h.round.disconnected(h.now, player);
                        Ok(())
                    }
                    15 => {
                        h.round.connected(player);
                        Ok(())
                    }
                    _ => Ok(()),
                };
                if done.is_err() {
                    assert!(h == before, "a refusal left a trace");
                }
            }
            // Messages and answers: some get lost, so they come again.
            if let Some(ask) = h.round.to_ask().copied().filter(|_| roll(3) == 0) {
                if let Some(yes) = ledger.hand_over(&ask).filter(|_| roll(2) == 0) {
                    gifts += u32::from(yes);
                    h.answer(ask.number, yes);
                    if roll(2) == 0 {
                        h.answer(ask.number, yes);
                    }
                }
            }
            let ended: Vec<(TripId, Settle)> = h.round.to_settle().map(|(t, s)| (t, s.clone())).collect();
            for (t, how) in ended {
                if roll(3) == 0 {
                    ledger.settle(t, &how);
                    outs += u32::from(matches!(&how, Settle::Close { home } if !home.is_empty()));
                    if roll(2) == 0 {
                        h.round.settled(t);
                    }
                }
            }
            h.run(1 + u64::from(roll(30 * S)));
            let saved = h.saved();
            h.round = Round::read(&mut Reader::new(&saved)).unwrap();
            assert!(h.saved() == saved);

            // Is there one of each, if the host burns down now?
            let mut lost = Ledger { lines: ledger.lines.clone(), last: None };
            for (_, line) in lost.lines.values_mut().filter(|(_, l)| *l == Line::Open) {
                *line = Line::Void;
                voids += 1;
            }
            for (item, n) in lost.home() {
                assert!(n <= all[&item], "seed {seed}: {n} of {item:?} come home, but there were only {}", all[&item]);
            }
            assert!(h.now < START + 3 * rules().length, "it never ends");
        }
        let mut sum = ledger.home();
        h.inside().iter().for_each(|(i, n)| plus(&mut sum, *i, *n));
        sum.retain(|_, n| *n > 0);
        assert_eq!(sum, all, "seed {seed}");
    }
    assert!(gifts > 100 && outs > 300 && voids > 1000, "too little happened: {gifts} {outs} {voids}");
}

/// The same on the worst line: messages come late, twice and out of order, and the server
/// goes back to its last save again and again. Messages speak only of what was saved. What
/// was brought and what was found are different kinds here, so no copy can hide.
#[test]
fn nothing_is_copied_when_the_server_falls_back() {
    let brought = [item("rope"), item("workshop_heart")];
    let found = [item("plank"), item("nail")];
    let (mut yeses, mut crashes, mut homes) = (0, 0, 0);
    for seed in 0..400 {
        let mut rng = Rng::new(seed, "strict");
        let mut roll = |n: u64| rng.below(n) as u32;
        let mut h = Host::new(Size::Squad {});
        let mut l = Ledger::default();
        let mut all_b = Goods::new();
        let mut all_f = Goods::new();
        for n in 0..6 {
            let mut g = goods(&[(brought[0], 1 + roll(40))]);
            if roll(2) == 0 {
                g.insert(brought[1], 1);
            }
            g.iter().for_each(|(i, n)| plus(&mut all_b, *i, *n));
            l.lines.insert(trip(n), (g.clone(), Line::Open));
            h.arrive(&[(n, n, g)]).unwrap();
        }
        let mut disk = (h.clone(), all_f.clone());
        let mut asks: Vec<HandOver> = vec![];
        let mut settles: Vec<(TripId, Settle)> = vec![];
        let mut answers: Vec<(u64, bool)> = vec![];
        let mut dones: Vec<TripId> = vec![];
        let mut steps = 0;
        while !h.round.is_done(h.now) || !disk.0.round.is_done(disk.0.now) {
            steps += 1;
            assert!(steps < 20000, "stuck seed {seed}");
            let pl = p(roll(6));
            match roll(22) {
                0..=2 if h.bags.has_room(pl, found[0], 40) && h.now < START + rules().length => {
                    let (i, n) = (found[roll(2) as usize], 1 + roll(20));
                    plus(h.bags.0.get_mut(&pl).unwrap(), i, n);
                    plus(&mut all_f, i, n);
                }
                3..=5 => {
                    let i = if roll(2) == 0 { brought[roll(2) as usize] } else { found[roll(2) as usize] };
                    let _ = h.drop(pl, i, 1 + roll(12));
                }
                6..=9 => {
                    let ps = h.piles();
                    if !ps.is_empty() {
                        let _ = h.take(pl, ps[roll(ps.len() as u64) as usize].0);
                    }
                }
                10 => {
                    let _ = h.stash(pl, brought[0], 1 + roll(9));
                }
                11 => {
                    let _ = h.unstash(pl, brought[0], 1 + roll(9));
                }
                12 => {
                    let _ = h.round.start_leaving(rules(), h.now, pl);
                }
                13 if roll(15) == 0 => h.die(pl),
                14 => {
                    h.round.disconnected(h.now, pl);
                }
                15 => {
                    h.round.connected(pl);
                }
                16 => disk = (h.clone(), all_f.clone()),
                17 if roll(3) == 0 => {
                    h = disk.0.clone();
                    h.epoch += 1;
                    disk.0.epoch = h.epoch;
                    all_f = disk.1.clone();
                    h.round = Round::read(&mut Reader::new(&h.saved())).unwrap();
                    crashes += 1;
                }
                18 => {
                    asks.extend(disk.0.round.to_ask().copied());
                    settles.extend(disk.0.round.to_settle().map(|(t, s)| (t, s.clone())));
                }
                19 => {
                    let t = u64::from(roll(20 * S));
                    h.run(t);
                }
                _ => {}
            }
            if !asks.is_empty() && roll(3) == 0 {
                let a = asks[roll(asks.len() as u64) as usize];
                if let Some(y) = l.hand_over(&a) {
                    yeses += u32::from(y);
                    answers.push((a.number, y));
                }
            }
            if !settles.is_empty() && roll(3) == 0 {
                let (t, s) = settles[roll(settles.len() as u64) as usize].clone();
                l.settle(t, &s);
                dones.push(t);
                homes += 1;
            }
            if !answers.is_empty() && roll(3) == 0 {
                let (n, y) = answers[roll(answers.len() as u64) as usize];
                h.answer(n, y);
            }
            if !dones.is_empty() && roll(3) == 0 {
                h.round.settled(dones[roll(dones.len() as u64) as usize]);
            }
            let mut v = Ledger { lines: l.lines.clone(), last: None };
            v.lines.values_mut().filter(|x| x.1 == Line::Open).for_each(|x| x.1 = Line::Void);
            let back = v.home();
            for (i, n) in &all_b {
                assert!(back.get(i).copied().unwrap_or(0) <= *n, "COPY seed {seed}");
            }
        }
        let mut sum = l.home();
        h.inside().iter().for_each(|(i, n)| plus(&mut sum, *i, *n));
        sum.retain(|_, n| *n > 0);
        let mut all = all_b;
        all_f.iter().for_each(|(i, n)| plus(&mut all, *i, *n));
        assert_eq!(sum, all, "seed {seed}");
    }
    assert!(yeses > 100 && crashes > 5000 && homes > 1000, "too little happened: {yeses} {crashes} {homes}");
}

#[test]
fn damaged_saves_never_panic() {
    let rope = item("rope");
    let mut h = Host::new(Size::Duo {});
    h.arrive(&[(1, 1, goods(&[(rope, 10)])), (2, 2, goods(&[(rope, 5)]))]).unwrap();
    h.drop(p(1), rope, 4).unwrap();
    h.take(p(2), h.piles()[0].0).unwrap();
    h.round.turn_away(trip(5)).unwrap();
    let good = h.saved();
    let mut rng = Rng::new(1, "damage");
    let mut read = 0;
    for _ in 0..20_000 {
        let mut bad = good.clone();
        for _ in 0..=rng.below(2) {
            let at = rng.below(bad.len() as u64) as usize;
            bad[at] = [0, 1, 127, 128, 255, rng.below(256) as u8][rng.below(6) as usize];
        }
        let Ok(round) = Round::read(&mut Reader::new(&bad)) else { continue };
        read += 1;
        let mut w = Host { round, ..h.clone() };
        w.bags.0 = (0..256).map(|n| (p(n), goods(&[(rope, 9)]))).collect();
        let _ = w.drop(p(1), rope, 3);
        if let Some(ask) = w.round.to_ask().copied() {
            w.answer(ask.number, true);
        }
        w.die(p(2));
        w.now += rules().length;
        w.round.tick(rules(), w.now, &w.bags, &|_| Pos::default());
    }
    assert!(read > 1000, "{read}");
}

#[test]
fn numbers_that_make_no_sense_are_refused() {
    let mut c = content().clone();
    c.balance.insert("expedition_length_seconds".into(), 100);
    assert_eq!(Rules::read(&c), Err("expedition_length_seconds".into()));
    c.balance.remove("expedition_pocket_slots");
    assert_eq!(Rules::read(&c), Err("expedition_pocket_slots".into()));
    assert_eq!(trip(3).to_bytes().len(), 3);
}
