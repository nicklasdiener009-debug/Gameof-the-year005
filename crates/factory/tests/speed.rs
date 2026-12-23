//! What a full world costs. Run it alone, in release mode:
//! cargo test -p ff-factory --release --test speed -- --ignored --nocapture

mod common;

use common::{assert_conserved, bytes, content, port};
use ff_api::*;
use ff_base::Rng;
use ff_content::*;
use ff_factory::Factory;
use std::time::Instant;

const SITES: u16 = 20;
const MODULES: u32 = 286;
/// Entities per module.
const ROOM: u32 = 80;

struct Builder<'a> {
    c: &'a Content,
    f: Factory,
    rng: Rng,
    site: SiteId,
    next: u32,
    machines: Vec<EntityId>,
    belts: u32,
    /// Machines of the module being built that need or give power.
    shafts: Vec<PortRef>,
    /// Free gearbox port of the network being built.
    open: Option<PortRef>,
}

impl Builder<'_> {
    fn id(&mut self) -> EntityId {
        self.next += 1;
        EntityId(self.next)
    }
    fn change(&mut self, change: SiteChange) {
        self.f.change(self.c, self.site, &change).unwrap_or_else(|e| panic!("{change:?}: {e:?}"));
    }
    fn machine(&mut self, name: &str, recipe: Option<&str>, deposit: Option<&str>) -> u32 {
        let entity = self.id();
        let kind = self.c.find_machine(name).unwrap();
        let deposit = deposit.map(|d| Deposit { item: self.c.find_item(d).unwrap(), purity_pct: 100 });
        self.change(SiteChange::AddMachine { entity, kind, deposit, team: TeamId(0) });
        if let Some(r) = recipe {
            self.change(SiteChange::SetRecipe { entity, recipe: Some(self.c.find_recipe(r).unwrap()) });
        }
        let m = self.c.machine(kind).unwrap();
        if let Some(i) = m.ports.iter().position(|p| p.kind == PortKind::Shaft) {
            self.shafts.push(PortRef { entity, port: i as u8 });
            self.machines.push(entity);
        }
        entity.0
    }
    fn junction(&mut self, name: &str) -> u32 {
        let entity = self.id();
        self.change(SiteChange::AddJunction { entity, kind: self.c.find_transport(name).unwrap(), team: TeamId(0) });
        entity.0
    }
    fn belt(&mut self, name: &str, from: (u32, u8), to: (u32, u8)) {
        let entity = self.id();
        let kind = self.c.find_transport(name).unwrap();
        let gap = self.c.transport(kind).unwrap().gap_ticks;
        let travel = gap + 10 + self.rng.below(200) as u32;
        let (from, to) = (port(from.0, from.1), port(to.0, to.1));
        self.change(SiteChange::AddBelt { entity, kind, from, to, travel, gap });
        self.belts += 1;
    }
    /// Hangs everything new on a chain of gearboxes.
    fn power(&mut self) {
        let kind = self.c.find_transport("shaft_1").unwrap();
        for two in std::mem::take(&mut self.shafts).chunks(2) {
            let gear = self.junction("gearbox_1");
            for (i, end) in self.open.into_iter().chain(two.iter().copied()).enumerate() {
                let entity = self.id();
                self.change(SiteChange::AddShaft { entity, kind, a: port(gear, i as u8), b: end });
            }
            self.open = Some(port(gear, 3));
        }
    }

    /// Two mines, two hearths, two benches: iron straps.
    fn iron(&mut self) {
        let (merger, splitter) = (self.junction("merger"), self.junction("splitter"));
        self.belt("belt_2", (merger, 0), (splitter, 0));
        let store = self.machine("storehouse", None, None);
        for i in 0..2 {
            let mine = self.machine("mine_head_1", None, Some("iron_ore"));
            self.belt("belt_1", (mine, 0), (merger, 1 + i));
            let hearth = self.machine("hearth", Some("iron_bar"), None);
            self.belt("belt_1", (splitter, 1 + i), (hearth, 0));
            let bench = self.machine("shaping_bench", Some("iron_strap"), None);
            self.belt("belt_1", (hearth, 1), (bench, 0));
            self.belt("belt_1", (bench, 1), (store, i));
        }
    }

    /// Planks from one lodge become pegs, and both become cog wheels.
    fn wood(&mut self) {
        let lodge = self.machine("foresters_lodge", None, Some("oak_log"));
        let (logs, planks) = (self.junction("splitter"), self.junction("splitter"));
        self.belt("belt_2", (lodge, 0), (logs, 0));
        let a = self.machine("shaping_bench", Some("plank"), None);
        let b = self.machine("shaping_bench", Some("plank"), None);
        self.belt("belt_1", (logs, 1), (a, 0));
        self.belt("belt_1", (logs, 2), (b, 0));
        self.belt("belt_1", (a, 1), (planks, 0));
        let store = self.machine("storehouse", None, None);
        let pegs = [0, 1].map(|i| {
            let peg = self.machine("shaping_bench", Some("peg"), None);
            self.belt("belt_1", (planks, 1 + i), (peg, 0));
            peg
        });
        let cog = self.machine("joiner_bench", Some("cog_wheel"), None);
        self.belt("belt_1", (b, 1), (cog, 0));
        self.belt("belt_2", (pegs[0], 1), (cog, 1));
        self.belt("belt_2", (pegs[1], 1), (store, 0));
        self.belt("belt_1", (cog, 2), (store, 1));
    }
}

fn full_world(c: &Content, wheel_every: u32) -> Builder<'_> {
    let mut b = Builder {
        c,
        f: Factory::new(c, SITES),
        rng: Rng::new(1, "speed"),
        site: SiteId(0),
        next: 0,
        machines: vec![],
        belts: 0,
        shafts: vec![],
        open: None,
    };
    let mut open = vec![None; usize::from(SITES)];
    // Players don't build everything at the same moment.
    for module in 0..MODULES {
        for site in 0..SITES {
            b.site = SiteId(site);
            // Networks are weighed at a tick that follows from their smallest entity.
            b.next = (u32::from(site) * MODULES + module) * ROOM + b.rng.below(20) as u32;
            // 20 modules hang on one network.
            b.open = if module % 20 == 0 { None } else { open[usize::from(site)] };
            if module % 2 == 0 {
                b.iron();
            } else {
                b.wood();
            }
            if module % wheel_every == 0 {
                b.machine("water_wheel", None, None);
            }
            b.power();
            open[usize::from(site)] = b.open;
        }
        for _ in 0..1 + b.rng.below(5) {
            b.f.tick(c);
        }
    }
    b
}

#[test]
#[ignore = "a measurement, for release mode"]
fn a_full_world() {
    let c = content();
    for (what, wheel_every) in [("enough power", 1), ("too little power", 2)] {
        let mut b = full_world(&c, wheel_every);
        (0..6000).for_each(|_| b.f.tick(&c));
        // The same ticks three times: what is slow only once is the computer, not the factory.
        let start = b.f.clone();
        let mut runs = vec![];
        for _ in 0..3 {
            b.f = start.clone();
            let run: Vec<f64> = (0..2400)
                .map(|_| {
                    let t = Instant::now();
                    b.f.tick(&c);
                    t.elapsed().as_secs_f64() * 1e3
                })
                .collect();
            runs.push(run);
        }
        let mut times = runs.concat();
        let average = times.iter().sum::<f64>() / times.len() as f64;
        times.sort_by(f64::total_cmp);
        let mut best: Vec<f64> = (0..2400).map(|i| runs.iter().map(|r| r[i]).fold(f64::MAX, f64::min)).collect();
        best.sort_by(f64::total_cmp);
        let (steady, steady_most) = (best[best.len() - 1], best[best.len() * 99 / 100]);

        // Water wheels show no progress; they always run.
        let (mut working, mut crafters) = (0, 0);
        for _ in 0..10 {
            (0..97).for_each(|_| b.f.tick(&c));
            for v in b.machines.iter().map(|e| b.f.view(&c, *e).unwrap()) {
                working += u32::from(v.progress.is_some_and(|p| p < 1000) && v.power_pct > 0);
            }
            crafters += b.machines.len() as u32 - MODULES.div_ceil(wheel_every) * u32::from(SITES);
        }
        let items: u64 = b.f.inside().values().sum();
        println!("{what}: {} machines, {} belts, {items} items inside", b.machines.len(), b.belts);
        println!("  {} of 100 crafters and extractors at work at any moment", 100 * working / crafters);
        let (most, worst) = (times[times.len() * 99 / 100], times[times.len() - 1]);
        println!("  tick: average {average:.2} ms, 99% under {most:.2} ms, worst {worst:.2} ms");
        println!("  worst of 2400 ticks, taking the best of 3 runs of each: {steady:.2} ms");
        let t = Instant::now();
        let size: usize = (0..SITES).map(|s| bytes(&b.f, s).len()).sum();
        println!("  write all sites: {:.1} ms, {size} bytes", t.elapsed().as_secs_f64() * 1e3);
        let saved: Vec<_> = (0..SITES).map(|s| bytes(&b.f, s)).collect();
        let t = Instant::now();
        let mut fresh = Factory::new(&c, SITES);
        for (s, bytes) in saved.iter().enumerate() {
            fresh.read_site(&c, SiteId(s as u16), &mut ff_base::Reader::new(bytes)).unwrap();
        }
        let read = t.elapsed().as_secs_f64() * 1e3;
        let t = Instant::now();
        fresh.tick(&c);
        println!("  read all sites: {read:.1} ms, first tick after it {:.2} ms", t.elapsed().as_secs_f64() * 1e3);
        assert_conserved(&b.f, "in the full world");
        // The budgets of docs/plan/QUALITY.md: belts and machines 3 ms of a tick, the whole save 25 MB.
        assert!(steady_most < 3.0, "over the budget: 99% of ticks under {steady_most} ms");
        assert!(steady < 15.0, "over the budget: a tick of {steady} ms");
        assert!(size < 10_000_000, "over the budget: the factories take {size} bytes of the save");
    }
}

/// Hearths in a row on one network, each on its own gearbox, and all of them at work.
#[test]
#[ignore = "a measurement, for release mode"]
fn many_shafts_in_one_tick() {
    const HEARTHS: u32 = 10_000;
    let c = content();
    let find = |name: &str| c.find_transport(name).unwrap();
    let (gear, kind) = (find("gearbox_1"), find("shaft_1"));
    let (hearth, wheel) = (c.find_machine("hearth").unwrap(), c.find_machine("water_wheel").unwrap());
    let recipe = c.find_recipe("iron_bar");
    let iron = c.find_item("iron_ore").unwrap();
    let drive = c.machine(hearth).unwrap().ports.iter().position(|p| p.kind == PortKind::Shaft).unwrap() as u8;
    let mut f = Factory::new(&c, 1);
    let mut next = 5 * HEARTHS;
    let mut shaft = |a, b| {
        next += 1;
        SiteChange::AddShaft { entity: EntityId(next), kind, a, b }
    };
    let change = |f: &mut Factory, change: &SiteChange| {
        f.change(&c, SiteId(0), change).unwrap_or_else(|e| panic!("{change:?}: {e:?}"));
    };
    // Gearbox 3i with hearth 3i+1 on it, on every second one a wheel 3i+2.
    let mut spine = vec![];
    for i in 0..HEARTHS {
        let e = |n| EntityId(3 * i + n);
        change(&mut f, &SiteChange::AddJunction { entity: e(0), kind: gear, team: TeamId(0) });
        change(&mut f, &SiteChange::AddMachine { entity: e(1), kind: hearth, deposit: None, team: TeamId(0) });
        change(&mut f, &SiteChange::SetRecipe { entity: e(1), recipe });
        change(&mut f, &SiteChange::Put { entity: e(1), item: iron, amount: 50 });
        change(&mut f, &shaft(port(3 * i, 2), port(3 * i + 1, drive)));
        if i % 2 == 0 {
            change(&mut f, &SiteChange::AddMachine { entity: e(2), kind: wheel, deposit: None, team: TeamId(0) });
            change(&mut f, &shaft(port(3 * i, 3), port(3 * i + 2, 0)));
        }
        if i > 0 {
            let line = shaft(port(3 * i - 3, 1), port(3 * i, 0));
            change(&mut f, &line);
            spine.push(line);
        }
    }
    (0..50).for_each(|_| f.tick(&c));
    let working = (0..HEARTHS).filter(|i| f.view(&c, EntityId(3 * i + 1)).unwrap().progress.is_some()).count();
    assert_eq!(working, HEARTHS as usize);
    let quiet: f64 = {
        let t = Instant::now();
        (0..20).for_each(|_| f.tick(&c));
        t.elapsed().as_secs_f64() * 1e3 / 20.0
    };
    let mut times = vec![];
    // Every tick cuts the spine at 100 places and mends the 100 places of the tick before.
    let places = |round: usize| (0..100).map(move |i| i * 99 + round % 7);
    for round in 0..40 {
        let gone: Vec<_> = places(round).map(|p| &spine[p]).collect();
        let back: Vec<_> = if round == 0 { vec![] } else { places(round - 1).map(|p| &spine[p]).collect() };
        let t = Instant::now();
        for line in back {
            change(&mut f, line);
        }
        for line in gone {
            let SiteChange::AddShaft { entity, .. } = line else { unreachable!() };
            change(&mut f, &SiteChange::Remove { entity: *entity });
        }
        f.tick(&c);
        if round > 0 {
            times.push(t.elapsed().as_secs_f64() * 1e3);
        }
    }
    let saved = bytes(&f, 0);
    let mut fresh = Factory::new(&c, 1);
    fresh.read_site(&c, SiteId(0), &mut ff_base::Reader::new(&saved)).unwrap();
    assert_eq!(bytes(&fresh, 0), saved);
    times.sort_by(f64::total_cmp);
    let (median, worst) = (times[times.len() / 2], times[times.len() - 1]);
    println!("100 shafts added and 100 removed, {HEARTHS} hearths on one network:");
    println!("  median {median:.2} ms, worst {worst:.2} ms; a tick without changes {quiet:.2} ms");
    assert!(median < 10.0, "over the budget: {median} ms");
}

/// Many short pipes, and one row of tanks far longer than anybody builds.
#[test]
#[ignore = "a measurement, for release mode"]
fn many_thousands_of_pipes() {
    const ROWS: u32 = 10_000;
    const LONG: u32 = 2_000;
    let c = content();
    let machine = |name: &str| c.find_machine(name).unwrap();
    let opening = |name: &str, flow| {
        let ports = &c.machine(machine(name)).unwrap().ports;
        ports.iter().position(|p| p.kind == PortKind::Pipe && p.flow == flow).unwrap() as u8
    };
    let (out, into) = (opening("cistern", Flow::Out), opening("cistern", Flow::In));
    let kind = c.find_transport("pipe_1").unwrap();
    let mut f = Factory::new(&c, 1);
    let change = |f: &mut Factory, change: &SiteChange| {
        f.change(&c, SiteId(0), change).unwrap_or_else(|e| panic!("{change:?}: {e:?}"));
    };
    let add = |entity, name: &str| SiteChange::AddMachine {
        entity: EntityId(entity),
        kind: machine(name),
        deposit: (name == "water_intake").then(|| Deposit { item: c.find_item("water").unwrap(), purity_pct: 100 }),
        team: TeamId(0),
    };
    let pipe = |entity, from, to| SiteChange::AddPipe { entity: EntityId(entity), kind, from, to, heights: (0, 0) };
    let measure = |f: &mut Factory, what: &str| {
        let mut times: Vec<f64> = (0..400)
            .map(|_| {
                let t = Instant::now();
                f.tick(&c);
                t.elapsed().as_secs_f64() * 1e3
            })
            .collect();
        times.sort_by(f64::total_cmp);
        println!("{what}: median {:.3} ms, 99% {:.3} ms, worst {:.3} ms", times[200], times[396], times[399]);
        times[200]
    };

    // Intake, cistern, vat: ten thousand times, each with a wheel.
    let drives = [("water_intake", 0), ("boiling_vat", 0)].map(|(name, _)| {
        c.machine(machine(name)).unwrap().ports.iter().position(|p| p.kind == PortKind::Shaft).unwrap() as u8
    });
    let shaft = c.find_transport("shaft_1").unwrap();
    for i in 0..ROWS {
        let e = 21 * i;
        for (n, name) in
            [(0, "water_intake"), (1, "cistern"), (2, "boiling_vat"), (3, "water_wheel"), (4, "water_wheel")]
        {
            change(&mut f, &add(e + n, name));
        }
        change(&mut f, &SiteChange::SetRecipe { entity: EntityId(e + 2), recipe: c.find_recipe("tannin") });
        for n in 0..2 {
            let (a, b) = (port(e + 3 + n, 0), port(e + 2 * n, drives[n as usize]));
            change(&mut f, &SiteChange::AddShaft { entity: EntityId(e + 5 + n), kind: shaft, a, b });
        }
        change(&mut f, &pipe(e + 7, port(e, opening("water_intake", Flow::Out)), port(e + 1, into)));
        change(&mut f, &pipe(e + 8, port(e + 1, out), port(e + 2, opening("boiling_vat", Flow::In))));
        // Players don't build everything at the same moment.
        if i % 50 == 0 {
            f.tick(&c);
        }
    }
    (0..100).for_each(|_| f.tick(&c));
    let many = measure(&mut f, "20,000 pipes with 10,000 intakes, cisterns and vats");
    let t = Instant::now();
    let saved = bytes(&f, 0);
    println!("  written in {:.1} ms, {} bytes", t.elapsed().as_secs_f64() * 1e3, saved.len());
    let t = Instant::now();
    let mut fresh = Factory::new(&c, 1);
    fresh.read_site(&c, SiteId(0), &mut ff_base::Reader::new(&saved)).unwrap();
    println!("  read in {:.1} ms", t.elapsed().as_secs_f64() * 1e3);
    assert_conserved(&f, "with many pipes");

    let mut f = Factory::new(&c, 1);
    for i in 0..LONG {
        change(&mut f, &add(2 * i, "cistern"));
        if i > 0 {
            change(&mut f, &pipe(2 * i + 1, port(2 * i - 2, out), port(2 * i, into)));
        }
    }
    // Water in all of them, and only the ticks in which they share it.
    change(&mut f, &add(2 * LONG, "water_intake"));
    change(&mut f, &add(2 * LONG + 1, "water_wheel"));
    change(
        &mut f,
        &SiteChange::AddShaft {
            entity: EntityId(2 * LONG + 2),
            kind: shaft,
            a: port(2 * LONG + 1, 0),
            b: port(2 * LONG, drives[0]),
        },
    );
    change(&mut f, &pipe(2 * LONG + 3, port(2 * LONG, opening("water_intake", Flow::Out)), port(0, into)));
    (0..6000).for_each(|_| f.tick(&c));
    assert!(f.view(&c, EntityId(2 * LONG - 2)).unwrap().inside[0].amount > 0);
    let mut due: Vec<f64> = (0..400)
        .map(|_| {
            let t = Instant::now();
            f.tick(&c);
            t.elapsed().as_secs_f64() * 1e3
        })
        .collect();
    due.sort_by(f64::total_cmp);
    let long = due[390];
    println!("2,000 cisterns with water in one row: {long:.3} ms, once a second");
    let saved = bytes(&f, 0);
    let t = Instant::now();
    fresh.read_site(&c, SiteId(0), &mut ff_base::Reader::new(&saved)).unwrap();
    println!("  read in {:.1} ms", t.elapsed().as_secs_f64() * 1e3);
    let t = Instant::now();
    for i in 1..=100 {
        let entity = 2 * (i * (LONG / 101)) + 1;
        change(&mut f, &SiteChange::Remove { entity: EntityId(entity) });
        change(&mut f, &pipe(entity, port(entity - 3, out), port(entity - 1, into)));
    }
    let each = t.elapsed().as_secs_f64() * 1e3 / 100.0;
    println!("  cutting it and joining it again: {each:.3} ms");

    // Without any tank: a row of crosses, each with an intake and a vat that has enough.
    let mut f = Factory::new(&c, 1);
    let cross = c.find_transport("pipe_cross").unwrap();
    for i in 0..LONG {
        let e = 10 * i;
        for (n, name) in [(1, "water_intake"), (2, "water_wheel"), (3, "boiling_vat")] {
            change(&mut f, &add(e + n, name));
        }
        change(&mut f, &SiteChange::AddJunction { entity: EntityId(e), kind: cross, team: TeamId(0) });
        change(&mut f, &SiteChange::SetRecipe { entity: EntityId(e + 3), recipe: c.find_recipe("tannin") });
        let (a, b) = (port(e + 2, 0), port(e + 1, drives[0]));
        change(&mut f, &SiteChange::AddShaft { entity: EntityId(e + 4), kind: shaft, a, b });
        change(&mut f, &pipe(e + 5, port(e + 1, opening("water_intake", Flow::Out)), port(e, 1)));
        change(&mut f, &pipe(e + 6, port(e, 3), port(e + 3, opening("boiling_vat", Flow::In))));
        if i > 0 {
            change(&mut f, &pipe(e + 7, port(e - 10, 2), port(e, 0)));
        }
    }
    (0..6000).for_each(|_| f.tick(&c));
    let mut due: Vec<f64> = (0..400)
        .map(|_| {
            let t = Instant::now();
            f.tick(&c);
            t.elapsed().as_secs_f64() * 1e3
        })
        .collect();
    due.sort_by(f64::total_cmp);
    let crosses = due[390];
    println!("2,000 crosses with intakes and full vats: {crosses:.3} ms, once a second");
    assert!(many < 2.0 && long < 2.0 && each < 5.0 && crosses < 2.0, "over the budget: {many} {long} {each} {crosses}");
}

/// A pump line is one body: sharing out its water and reading it must not grow with the cube
/// of its length.
#[test]
#[ignore = "a measurement, for release mode"]
fn a_long_line_of_pumps() {
    const LONG: u32 = 1000;
    let mut c = content();
    let cistern = c.find_machine("cistern").unwrap();
    c.machines[usize::from(cistern.0)].tank_l = 4;
    let intake = c.find_machine("water_intake").unwrap();
    c.machines[usize::from(intake.0)].power_w = 0;
    let opening = |id: MachineId, flow| {
        let ports = &c.machine(id).unwrap().ports;
        ports.iter().position(|p| p.kind == PortKind::Pipe && p.flow == flow).unwrap() as u8
    };
    let (out, into) = (opening(cistern, Flow::Out), opening(cistern, Flow::In));
    let (pipe, pump) = (c.find_transport("pipe_1").unwrap(), c.find_transport("pump_1").unwrap());
    let mut f = Factory::new(&c, 1);
    let change = |f: &mut Factory, change: &SiteChange| {
        f.change(&c, SiteId(0), change).unwrap_or_else(|e| panic!("{change:?}: {e:?}"));
    };
    let join = |f: &mut Factory, entity, from, to| {
        let entity = EntityId(entity);
        change(f, &SiteChange::AddPipe { entity, kind: pipe, from, to, heights: (0, 0) });
    };
    let water = Some(Deposit { item: c.find_item("water").unwrap(), purity_pct: 100 });
    let add =
        |entity, kind, deposit| SiteChange::AddMachine { entity: EntityId(entity), kind, deposit, team: TeamId(0) };
    change(&mut f, &add(1, intake, water));
    change(&mut f, &add(2, cistern, None));
    join(&mut f, 3, port(1, opening(intake, Flow::Out)), port(2, into));
    let mut last = 2;
    for i in 0..LONG {
        let at = 10 + 4 * i;
        change(&mut f, &SiteChange::AddJunction { entity: EntityId(at), kind: pump, team: TeamId(0) });
        change(&mut f, &add(at + 1, cistern, None));
        join(&mut f, at + 2, port(last, out), port(at, 0));
        join(&mut f, at + 3, port(at, 1), port(at + 1, into));
        last = at + 1;
    }
    let worst = (0..3000)
        .map(|_| {
            let t = Instant::now();
            f.tick(&c);
            t.elapsed().as_secs_f64() * 1e3
        })
        .fold(0.0, f64::max);
    println!("{LONG} pumps in one line: worst tick {worst:.3} ms");
    let saved = bytes(&f, 0);
    let mut fresh = Factory::new(&c, 1);
    let t = Instant::now();
    fresh.read_site(&c, SiteId(0), &mut ff_base::Reader::new(&saved)).unwrap();
    println!("  read in {:.1} ms", t.elapsed().as_secs_f64() * 1e3);
}
