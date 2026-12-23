//! Tells `ff-sound` what stands, runs and walks around the player. It decides what is heard.

use crate::draw::{state, Drawing, SHAFT};
use ff_api::{Box3, BuildKind, EntityId, Event, PlayerCommand, PlayerId, RaidSide, Solids};
use ff_base::Pos;
use ff_client_core::c::{FfBlow, FfDoor, FfNote};
use ff_client_core::{Client, Happened, Moving, NearMachine, Shape, SwordDoing};
use ff_content::{ItemId, StructureId};
use ff_drawing::wrapped;
use ff_protocol::{BodyNews, Doing};
use ff_sound::{desk, Air, Band, Book, Ear, Head, Machine, Mood, Place, Post, Room, Speaker, State, Volumes, Walker};
use std::collections::BTreeMap;
use std::sync::Arc;

// What is heard belongs to what is seen.
const _: () = assert!(ff_drawing::TURNS == ff_sound::TURNS);

/// Metres. A machine that stops is heard at 40 m.
const NEAR: f64 = 48.0;
/// The murmur of a factory comes from farther away.
const FAR: f64 = 220.0;
/// Seconds between two looks at what is near, and at everything else.
const LOOKS: f64 = 0.1;
const FAR_LOOKS: f64 = 1.0;
/// Seconds in a simulation step.
const TICK: f64 = 0.05;
/// Metres between two places where the land is looked at.
const AROUND: f32 = 9.0;
/// More than this comes into sight, and isn't built just now.
const BUILT_AT_ONCE: usize = 3;

/// Seconds between two strikes of somebody who goes on gathering or crafting.
const STRIKES_EVERY: f64 = 0.9;
/// Seconds for which the music is asked for its cue, so that the sound card's thread sees it.
const CUE: f64 = 2.0;
/// A roof is looked for above the head, up to this far above the feet.
const HEAD_MM: i32 = 2100;
const ROOF_MM: i32 = 12_000;
/// The number of the cave of the big map in `lands.json`.
const CAVE: usize = 19;
/// Metres a second below which a horse or a cart stands.
const MOVES: f64 = 0.2;
/// Metres between two hoof falls, and seconds between two beginnings of rolling wheels.
const HOOF_EVERY: f64 = 0.8;
const ROLLS_EVERY: f64 = 4.5;
/// Seconds between two strokes of the oars, or of legs that swim.
const STROKE_EVERY: f64 = 1.5;
/// The snow of a season covers the ground from this share of 1000.
const SNOWED: u16 = 500;

/// What only the engine knows.
#[derive(Clone, Copy, Debug, Default)]
pub struct Hears {
    /// Since the last call.
    pub seconds: f32,
    /// The camera: metres, and radians clockwise from north.
    pub head: Head,
    /// 0 to 1 each. Below 0: as the sky of the world has it.
    pub wind: f32,
    pub night: f32,
    pub rain: f32,
    pub volumes: Volumes,
    /// Volume of the music, 0 to 1.
    pub music: f32,
    /// The main menu is shown: it has a piece of its own.
    pub menu: bool,
}

/// What stands there, as the ear was told.
struct Known {
    at: Place,
    /// Told to the ear as a machine.
    sounds: bool,
    /// As a player set it, when last looked at. `None` until then.
    set: Option<Settings>,
}

/// What a player changes at a machine.
#[derive(PartialEq)]
struct Settings {
    recipe: Option<u16>,
    on: bool,
    speed: u8,
    tier: u8,
    part_missing: bool,
    parts: Vec<Option<ItemId>>,
}

/// The surroundings, looked at once a second.
#[derive(Default)]
struct Land {
    trees: f32,
    water: Option<Place>,
}

pub struct Listening {
    ear: Ear,
    post: Post,
    known: BTreeMap<EntityId, Known>,
    /// Squares with belts that the ear knows.
    belts: Vec<(i32, i32)>,
    now: f64,
    next: f64,
    next_far: f64,
    /// When the sound of the fair, plague or siege is over.
    next_bed: f64,
    land: Land,
    /// Whether walls or a roof close the player in, looked at with the machines.
    room: Room,
    build: usize,
    remove: usize,
    /// When each player who gathers or crafts strikes next.
    working: BTreeMap<u32, (Doing, f64)>,
    /// Until when the music is asked for the cue of a finished stage.
    cue_until: f64,
    ended: bool,
    /// Who holds a sword, and whether they strike.
    armed: BTreeMap<u32, bool>,
    events: Vec<String>,
    /// When the next hoof or stroke falls and the wheels roll on, by horse, cart or boat.
    rolling: BTreeMap<u32, (f64, f64)>,
    /// Machines of the own team whose key part raiders pulled in the raid that is on.
    robbed: Vec<EntityId>,
    /// The cue of a raid that just ended, as [`Mood::cue`] counts, and until when.
    raid_cue: (u8, f64),
    defends: bool,
}

impl Listening {
    /// Makes all sounds, which takes about a second.
    pub fn new() -> Result<(Self, Speaker), String> {
        let book = Arc::new(Book::new()?);
        let need = |name: &str| book.find(name).ok_or_else(|| format!("there is no sound {name}"));
        let (build, remove) = (need("build")?, need("remove")?);
        let (post, mut speaker) = desk(Arc::clone(&book));
        speaker.band(Band::new()?);
        let new = Self {
            ear: Ear::new(book)?,
            post,
            known: BTreeMap::new(),
            belts: vec![],
            now: 0.0,
            next: 0.0,
            next_far: 0.0,
            next_bed: 0.0,
            land: Land::default(),
            room: Room::Open,
            build,
            remove,
            working: BTreeMap::new(),
            cue_until: 0.0,
            ended: false,
            armed: BTreeMap::new(),
            events: vec![],
            rolling: BTreeMap::new(),
            robbed: vec![],
            raid_cue: (0, 0.0),
            defends: false,
        };
        Ok((new, speaker))
    }

    /// A sound of the menus, or of something that happened at a place. `false`: there is no such sound.
    pub fn play(&mut self, name: &str, at: Option<Place>, strength: f32) -> bool {
        let sound = self.ear.book().find(name);
        sound.inspect(|&s| self.ear.happen(s, at, strength)).is_some()
    }

    /// The game events heard by the last [`Listening::hear`] and [`Listening::told`], for tests.
    pub fn events(&self) -> &[String] {
        &self.events
    }

    /// What closes the player in, for tests.
    #[doc(hidden)]
    pub fn room(&self) -> Room {
        self.room
    }

    fn event(&mut self, name: &str, which: usize, at: Option<Place>) {
        if self.ear.event(name, which, at) {
            self.events.push(name.into());
        }
    }

    /// What the last update told, once, after [`Listening::hear`]. Built and removed things are
    /// heard from `built` and `gone` there, so their notes add nothing.
    pub fn told(&mut self, client: &Client, notes: &[FfNote], doors: &[FfDoor], built: &[EntityId]) {
        // The numbers are those of `FfNote.what` in `ff_client.h`. Events are heard in [`Listening::happened`].
        if notes.iter().any(|n| n.what == 2) {
            self.event("Answer.Refused", 0, None);
        }
        for d in doors {
            // A door that only comes into sight has not moved.
            let e = EntityId(d.entity);
            if self.now > 1.0 && !built.contains(&e) {
                if let Some(at) = place(client, e) {
                    self.event("Event.DoorMoved", usize::from(d.shut != 0), Some(at));
                }
            }
        }
        if !self.ended && client.end().is_some() {
            self.ended = true;
            self.event("ServerMessage.Bye", 0, None);
        }
    }

    /// What the blows of this update did, once, after [`Listening::hear`].
    pub fn fought(&mut self, client: &Client, blows: &[FfBlow]) {
        let me = client.player().map(|p| p.0);
        for b in blows {
            // The numbers are those of `FfBlow.what` in `ff_client.h`.
            let name = match b.what {
                1 => "Event.Struck",
                2 | 3 => "Event.Blocked",
                4 => "Event.Clashed",
                5 => "Event.Fell",
                6 => "Event.GotUp",
                // Only the own breath is near enough to be heard.
                7 if Some(b.who) == me => "Event.NewBreath",
                8 => "Event.Chanting",
                9 => "Event.SpellAimed",
                10 => "Event.SpellBurst",
                11 => "Event.SpellBroken",
                _ => continue,
            };
            // Falling and getting up come without a place: it is where the body is.
            let at = if b.what <= 4 || b.what >= 8 {
                Some([b.at.x, b.at.y, b.at.z].map(|v| v as f32))
            } else if Some(b.who) == me {
                None
            } else {
                let body = client.others().iter().find(|o| o.player.0 == b.who);
                let Some(body) = body else { continue };
                Some(body.feet.map(|mm| (mm / 1000.0) as f32))
            };
            let gear = |player: u32| client.swords().iter().find(|s| s.player.0 == player).map(|s| s.gear);
            let which = match b.what {
                1 => struck(gear(b.by), gear(b.who), b.part),
                2 | 3 => blocked(gear(b.by), gear(b.who)),
                // A burst that met somebody sounds like a hit.
                _ => usize::from(b.what == 10 && b.who > 0),
            };
            self.event(name, which, at);
            if b.what == 3 {
                // A parry rings on top, so that both know it without looking.
                self.event("Event.Clashed", 0, at);
            }
        }
    }

    /// Swords that are drawn, put away and swung. What a blow does is told by [`Listening::fought`].
    fn swords(&mut self, client: &Client) {
        let me = client.player();
        let mut armed = BTreeMap::new();
        for s in client.swords() {
            let at = (Some(s.player) != me).then(|| s.feet.map(|mm| (mm / 1000.0) as f32));
            // A bow is heard when it is drawn; its arrow and the staves are told as events.
            let bow = weapon(s.gear) == BOW;
            let strikes = if bow {
                matches!(s.doing, SwordDoing::WindsUp { .. })
            } else {
                matches!(s.doing, SwordDoing::Strikes { .. })
            };
            let swing = match weapon(s.gear) {
                1 | 2 => "swing_axe",
                FISTS => "fists_swing",
                BOW => "bow_draw",
                _ => "swing_sword",
            };
            match self.armed.get(&s.player.0).copied() {
                None if self.now > 1.0 => self.event("PlayerCommand.Draw", 0, at),
                Some(false) if strikes && self.play(swing, at, 1.0) => self.events.push(swing.into()),
                _ => {}
            }
            armed.insert(s.player.0, strikes);
        }
        for &player in self.armed.keys().filter(|p| !armed.contains_key(p)).copied().collect::<Vec<_>>().iter() {
            // Whoever went out of sight with the sword in the hand is not heard to put it away.
            let at = if me.is_some_and(|m| m.0 == player) {
                Some(None)
            } else {
                let body = client.others().iter().find(|o| o.player.0 == player);
                body.map(|o| Some(o.feet.map(|mm| (mm / 1000.0) as f32)))
            };
            if let Some(at) = at {
                self.event("PlayerCommand.Sheathe", 0, at);
            }
        }
        self.armed = armed;
    }

    /// Events, and what the own player's wishes did, once after each update.
    pub fn happened(&mut self, client: &Client, all: &[Happened]) {
        let mut said = vec![];
        for h in all {
            let Some((name, which, at)) = heard(client, h) else { continue };
            if matches!(h, Happened::Event(Event::StageReached { .. } | Event::Finished {})) {
                self.cue_until = self.now + CUE;
            }
            if let Happened::Event(e) = h {
                self.raid(e);
            }
            // Many at once are one.
            if !said.contains(&name) {
                self.event(&name, which, at);
                said.push(name);
            }
        }
    }

    /// Who was raided hears at the end whether something is gone.
    fn raid(&mut self, e: &Event) {
        match *e {
            Event::RaidStarted { side, .. } => {
                self.defends = matches!(side, RaidSide::Raided {});
                self.robbed.clear();
            }
            Event::PartStolen { machine, .. } => self.robbed.push(machine),
            Event::PartBack { machine } => self.robbed.retain(|m| *m != machine),
            Event::RaidEnded { counted, .. } => {
                if std::mem::take(&mut self.defends) && counted {
                    let lost = !self.robbed.is_empty();
                    self.raid_cue = (if lost { 3 } else { 2 }, self.now + CUE);
                }
                self.robbed.clear();
            }
            _ => {}
        }
    }

    /// Hooves of horses that go, the wheels of carts, and the water where any of them floats.
    fn riding(&mut self, client: &Client) {
        use ff_content::TransportKind::{Boat, Cart, Mount, Skiff};
        let own = client.vehicles().iter().map(|v| (v.entity.0, v.feet, f64::from(v.speed), v.kind));
        let carts = client.carts().iter().map(|c| (c.entity.0, c.feet, c.speed, c.kind));
        let mut rolling = BTreeMap::new();
        for (key, feet, speed, kind) in own.chain(carts) {
            let speed = speed.abs() / 1000.0;
            if speed < MOVES {
                continue;
            }
            let at = feet.map(|mm| (mm / 1000.0) as f32);
            let kind = client.content().transport(kind).map(|t| t.kind);
            let water = client.land().land().water(feet[0] as i32, feet[2] as i32);
            // A horse that swims is a metre and a half deep in it.
            let floats = match kind {
                Some(Boat | Skiff) => true,
                Some(Mount) => water.is_some_and(|w| f64::from(w) > feet[1] + 1200.0),
                _ => false,
            };
            let hoofs = !floats && matches!(kind, Some(Mount | Cart));
            let cart = !floats && !matches!(kind, Some(Mount));
            let (mut hoof, mut wheels) = self.rolling.get(&key).copied().unwrap_or((self.now, self.now));
            if floats && self.now >= hoof {
                self.play("splash", Some(at), 0.7);
                hoof = self.now + STROKE_EVERY;
            }
            if hoofs && self.now >= hoof {
                self.play("hoof", Some(at), 1.0);
                hoof = self.now + (HOOF_EVERY / speed).clamp(0.14, 0.6);
            }
            if cart && self.now >= wheels {
                self.play("wheel_rolls", Some(at), 1.0);
                wheels = self.now + ROLLS_EVERY;
            }
            rolling.insert(key, (hoof, wheels));
        }
        self.rolling = rolling;
    }

    /// Picks and hammers of those who gather or craft.
    fn workers(&mut self, client: &Client) {
        let me = client.me();
        let mut all: Vec<(u32, BodyNews, Option<Place>)> = vec![(0, me.does, None)];
        all.extend(client.others().iter().map(|o| {
            let at = o.feet.map(|mm| (mm / 1000.0) as f32);
            (o.player.0.saturating_add(1), o.does, Some(at))
        }));
        let mut working = BTreeMap::new();
        for (key, does, at) in all {
            let name = match does.doing {
                Doing::Gathering {} => "PlayerCommand.Mine",
                Doing::Crafting {} => "PlayerCommand.CraftByHand",
                _ => continue,
            };
            let mut next = self.working.get(&key).filter(|w| w.0 == does.doing).map_or(self.now, |w| w.1);
            if self.now >= next {
                self.event(name, 0, at);
                next = self.now + STRIKES_EVERY;
            }
            working.insert(key, (does.doing, next));
        }
        self.working = working;
    }

    /// The great fair, plague or siege can be heard from its place while it is on.
    fn beds(&mut self, client: &Client) {
        if self.now < self.next_bed {
            return;
        }
        let (tick, _) = client.moment();
        let on = client.calls().iter().find(|c| (c.begins..c.ends).contains(&tick));
        let Some((call, kind)) = on.and_then(|c| Some((c, client.content().calls.get(usize::from(c.kind))?))) else {
            return;
        };
        let at = [call.pos.x, call.pos.y, call.pos.z].map(|mm| mm as f32 / 1000.0);
        let name = format!("event_{}_bed", kind.id);
        let book = self.ear.book();
        let Some(take) = book.find(&name).and_then(|s| book.sounds[s].takes.first()) else { return };
        let seconds = take.len() as f64 / f64::from(ff_sound::RATE as u32);
        self.play(&name, Some(at), 1.0);
        self.next_bed = self.now + seconds;
    }

    /// Once a picture, after the update and after [`Drawing::show`]. `built` and `gone`: what the
    /// client told since the last call.
    pub fn hear(
        &mut self,
        client: &Client,
        drawing: Option<&Drawing>,
        built: &[EntityId],
        gone: &[EntityId],
        now: &Hears,
    ) {
        let (tick, part) = client.moment();
        // The clock of the picture, so that a hammer is heard when it is seen to land.
        let clock = drawing.map_or(wrapped((tick as f64 + f64::from(part)) * TICK), |d| d.clock().into());
        self.now += f64::from(now.seconds.clamp(0.0, 1.0));
        self.events.clear();

        for e in gone {
            if let Some(old) = self.known.remove(e) {
                self.ear.machine(e.0.into(), None);
                if gone.len() <= BUILT_AT_ONCE {
                    self.ear.happen(self.remove, Some(old.at), 1.0);
                }
            }
        }
        for &e in built {
            let Some(at) = place(client, e) else { continue };
            self.known.entry(e).or_insert(Known { at, sounds: false, set: None });
            if built.len() <= BUILT_AT_ONCE && self.now > 1.0 {
                self.ear.happen(self.build, Some(at), 1.0);
            }
        }

        let far = self.now >= self.next_far;
        if far || self.now >= self.next {
            self.next = self.now + LOOKS;
            let near = client.near(client.me().feet, if far { FAR } else { NEAR } * 1000.0);
            self.room = room(client);
            near.machines.iter().for_each(|m| self.machine(client, drawing, m));
            if far {
                self.next_far = self.now + FAR_LOOKS;
                self.belts(client, &near);
                self.land = land(client, now.head.at);
                let mut here: Vec<u32> = near.machines.iter().map(|m| m.entity).collect();
                here.sort_unstable();
                // What is out of sight stops to be heard, or it would run on for ever.
                for (e, k) in self.known.iter_mut().filter(|(e, k)| k.sounds && here.binary_search(&e.0).is_err()) {
                    self.ear.machine(e.0.into(), None);
                    // What changes out of sight makes no sound when it is seen again.
                    (k.sounds, k.set) = (false, None);
                }
            }
        }

        self.happened(client, client.happened());
        self.workers(client);
        self.swords(client);
        self.riding(client);
        self.beds(client);
        // The same for every player, from the tick alone.
        let sky = ff_weather::at(0, tick);
        let share = |n: i32| n as f32 / ff_weather::ALL as f32;
        let or_sky = |told: f32, sky: i32| if told < 0.0 { share(sky) } else { told };
        let wind = or_sky(now.wind, sky.wind);
        let night = or_sky(now.night, sky.light.night);
        let rain = or_sky(now.rain, sky.rain);

        self.ear.head(now.head);
        let Land { trees, water } = self.land;
        self.ear.air(Air { wind, trees, night, room: self.room, water });
        self.ear.rain(rain);
        let map = client.land();
        // The big map has chests of its own now; only an expedition has other spots.
        let away = map.blocks().spots.iter().any(|s| s.kind != "cache");
        let region = if away { 0 } else { region(client, now.head.at) };
        let land = match () {
            () if away => expedition(map.places(), now.head.at),
            () => at_place(map.places(), now.head.at).unwrap_or(region.into()),
        };
        self.ear.land(land);
        self.ear.walkers(&walkers(client), now.seconds);
        self.ear.look(clock, self.post.played());
        self.post.hand_over(&mut self.ear, now.head, self.room, now.volumes);
        let raid = &client.progress().raid;
        let tension = match () {
            () if raid.raiding || raid.raided => 1.0,
            () if raid.bound => 0.5,
            () if client.danger() > 0 => 0.5,
            () => 0.0,
        };
        let scene = match () {
            () if now.menu => 1,
            () if away => 2,
            () => 0,
        };
        // Blows silence the music by themselves.
        // Cue 1: a stage is finished; 2 and 3: a raid held off, or not.
        let cue = match () {
            () if self.now < self.cue_until => 1,
            () if self.now < self.raid_cue.1 => self.raid_cue.0,
            () => 0,
        };
        let own = client.content().stage(client.progress().stage).map_or(1, |s| s.order.clamp(1, 5) as u8);
        // Once the great clock runs, its twelfth stroke sounds for everybody.
        let stage = if client.progress().great_clock >= 5 { 5 } else { own };
        self.post.music(Mood { tension, night, stage, region, cue, scene, ..Mood::default() }, now.music);
    }

    fn machine(&mut self, client: &Client, drawing: Option<&Drawing>, m: &NearMachine) {
        let entity = EntityId(m.entity);
        let content = client.content();
        let Some(Shape::Block { kind: BuildKind::Machine { id }, .. }) =
            client.building().get(entity).map(|b| &b.shape)
        else {
            return;
        };
        let Some(is) = content.machine(*id) else { return };
        let Some(kind) = self.ear.book().find_kind(&is.id) else { return };
        let Some(at) = place(client, entity) else { return };
        let view = client.machine(entity);
        let set = view.map(|v| Settings {
            recipe: v.recipe.map(|r| r.0),
            on: v.on,
            speed: v.speed,
            tier: v.tier,
            part_missing: v.part_missing,
            parts: v.parts.to_vec(),
        });
        // Without its key part it works like the tier before.
        let level = set.as_ref().map_or(0, |s| s.tier.saturating_sub(s.part_missing.into()));
        if let (Some(old), Some(new)) = (self.known.get(&entity).and_then(|k| k.set.as_ref()), &set) {
            let changes = [
                (old.recipe != new.recipe, "SiteChange.SetRecipe", 0),
                (old.on != new.on, "SiteChange.SetSwitch", 0),
                (old.speed != new.speed, "SiteChange.SetSpeed", 0),
                (old.tier < new.tier, "SiteChange.Upgrade", 0),
                (
                    old.tier == new.tier && old.part_missing != new.part_missing,
                    "SiteChange.KeyPart",
                    new.part_missing.into(),
                ),
                (old.parts != new.parts, "SiteChange.SetPart", 0),
            ];
            for (_, name, which) in changes.into_iter().filter(|c| c.0) {
                self.event(name, which, Some(at));
            }
        }
        let state = match state(Some(is.kind), m) {
            ff_drawing::State::Running => State::Running,
            ff_drawing::State::Waiting => State::Waiting,
            ff_drawing::State::Blocked => State::Blocked,
            ff_drawing::State::NoPower => State::NoPower,
        };
        // Without a model it keeps a beat of its own.
        let (phase, rate) = drawing.and_then(|d| d.cycle(entity)).map_or_else(
            || ((f64::from(m.entity) * 0.618_034).fract() as f32, SHAFT / ff_drawing::TURNS as f32),
            |c| (c.phase, c.rate),
        );
        self.ear.machine(m.entity.into(), Some(Machine { kind, at, phase, rate, state, level }));
        self.known.insert(entity, Known { at, sounds: true, set });
    }

    fn belts(&mut self, client: &Client, near: &ff_client_core::Near) {
        let mut squares: BTreeMap<(i32, i32), Vec<Place>> = BTreeMap::new();
        for b in &near.belts {
            let goods = &near.goods[b.first_good as usize..][..b.good_count as usize];
            let moves = goods.is_empty() || goods.iter().any(|g| g.along_next > g.along);
            let Some(Shape::Line { points, .. }) = client.building().get(EntityId(b.entity)).map(|l| &l.shape) else {
                continue;
            };
            if !moves {
                continue;
            }
            for w in points.windows(2) {
                let (a, b) = (metres(&w[0]), metres(&w[1]));
                let long = (0..3).map(|n| (b[n] - a[n]).powi(2)).sum::<f32>().sqrt();
                for m in 0..long.ceil() as u32 {
                    let share = (m as f32 + 0.5) / long.ceil();
                    let at: Place = std::array::from_fn(|n| a[n] + (b[n] - a[n]) * share);
                    let square = ((at[0] / 64.0).floor() as i32, (at[2] / 64.0).floor() as i32);
                    squares.entry(square).or_default().push(at);
                }
            }
        }
        for old in std::mem::take(&mut self.belts) {
            if !squares.contains_key(&old) {
                self.ear.belts(old, []);
            }
        }
        self.belts = squares.keys().copied().collect();
        squares.into_iter().for_each(|(s, all)| self.ear.belts(s, all));
    }
}

fn metres(p: &ff_base::Pos) -> Place {
    [p.x, p.y, p.z].map(|mm| (f64::from(mm) / 1000.0) as f32)
}

/// The middle of something built.
fn place(client: &Client, entity: EntityId) -> Option<Place> {
    if let Some(b) = client.building().solid(entity) {
        let (low, high) = (metres(&b.low), metres(&b.high));
        return Some(std::array::from_fn(|n| (low[n] + high[n]) / 2.0));
    }
    match &client.building().get(entity)?.shape {
        Shape::Block { pos, .. } => Some(metres(pos)),
        Shape::Line { points, .. } => points.get(points.len() / 2).map(metres),
    }
}

fn structure(client: &Client, entity: EntityId) -> Option<&str> {
    let Shape::Block { kind: BuildKind::Structure { id }, .. } = client.building().get(entity)?.shape else {
        return None;
    };
    let id: StructureId = id;
    client.content().structure(id).map(|s| s.id.as_str())
}

fn is_of_wood(client: &Client, entity: EntityId) -> bool {
    structure(client, entity).is_some_and(|id| id.starts_with("timber") || id == "palisade")
}

/// Its place in the list of `Event.AlarmRang` in `events.json`: wire, geese, bell, mirror, dog.
fn alarm(client: &Client, entity: EntityId) -> usize {
    // The bell in the hub of a machine.
    let id = structure(client, entity).unwrap_or("bell");
    ["wire", "geese", "bell", "mirror", "dog"].iter().position(|w| id.contains(w)).unwrap_or(0)
}

/// The name in `events.json` of what happened, which of its sounds, and where.
fn heard(client: &Client, h: &Happened) -> Option<(String, usize, Option<Place>)> {
    fn variant(of: &impl std::fmt::Debug) -> String {
        let all = format!("{of:?}");
        all.split([' ', '{']).next().unwrap_or_default().into()
    }
    let mut which = 0;
    let (name, entity) = match h {
        Happened::Event(e) => {
            let entity = match *e {
                // Heard from what is built and gone, from the doors and from the blows.
                Event::Placed { .. }
                | Event::Removed { .. }
                | Event::DoorMoved { .. }
                | Event::Struck { .. }
                | Event::Blocked { .. }
                | Event::Clashed { .. }
                | Event::Fell { .. }
                | Event::GotUp { .. }
                | Event::NewBreath { .. } => return None,
                Event::WasFalse { .. } => return Some(("Outcome.WasFalse".into(), 0, None)),
                Event::WasReal { .. } => return Some(("Outcome.WasReal".into(), 0, None)),
                Event::PartDropped { pos } => {
                    return Some(("Event.PartDropped".into(), 0, Some(metres(&pos))));
                }
                Event::Noticed { pos, .. } => return Some(("Event.Noticed".into(), 0, Some(metres(&pos)))),
                Event::HorseDown { entity, .. } | Event::HorseUp { entity } => {
                    let v = client.vehicles().iter().find(|v| v.entity == entity);
                    let at = v.map(|v| v.feet.map(|mm| (mm / 1000.0) as f32));
                    return Some((format!("Event.{}", variant(e)), 0, at));
                }
                Event::WallAttacked { structure } => {
                    which = usize::from(!is_of_wood(client, structure));
                    Some(structure)
                }
                Event::AlarmRang { tool, .. } => {
                    which = alarm(client, tool);
                    Some(tool)
                }
                Event::WallBroken { structure } | Event::WallStands { structure } => Some(structure),
                Event::PartStolen { machine, .. } | Event::PartBack { machine } | Event::PartLost { machine, .. } => {
                    Some(machine)
                }
                _ => None,
            };
            (format!("Event.{}", variant(e)), entity)
        }
        Happened::Did(c) => {
            let (kind, entity) = match *c {
                // Heard from those at work, from the swords, from what the blows and walls tell,
                // and from the menus.
                PlayerCommand::Mine { .. }
                | PlayerCommand::CraftByHand { .. }
                | PlayerCommand::Draw {}
                | PlayerCommand::Sheathe {}
                | PlayerCommand::Damage { .. }
                | PlayerCommand::StopCrafting {} => return None,
                // A change at a machine that others hear, too, is told apart by looking at it.
                PlayerCommand::Take { entity, .. }
                | PlayerCommand::Put { entity, .. }
                | PlayerCommand::ResetPin { entity }
                | PlayerCommand::SetFilter { entity, .. }
                | PlayerCommand::Refit { entity, .. } => ("SiteChange", Some(entity)),
                PlayerCommand::Replace { entity, .. } => {
                    return Some(("SiteChange.Relay".into(), 0, place(client, entity)));
                }
                PlayerCommand::Sell { market, .. } | PlayerCommand::Buy { market, .. } => {
                    ("PlayerCommand", Some(market))
                }
                _ => ("PlayerCommand", None),
            };
            (format!("{kind}.{}", variant(c)), entity)
        }
    };
    Some((name, which, entity.and_then(|e| place(client, e))))
}

/// As `ff_combat` counts the weapons.
const FISTS: u8 = 4;
const BOW: u8 = 5;

fn weapon(gear: [u8; 4]) -> u8 {
    gear[0] & !ff_client_core::FINE
}

/// Which sound of `Event.Struck` a blow has: what it was given with, else what the struck part wears.
fn struck(by: Option<[u8; 4]>, who: Option<[u8; 4]>, part: i32) -> usize {
    match by.map(weapon) {
        Some(FISTS) => return 3,
        Some(BOW) => return 4,
        _ => {}
    }
    let worn = who.map_or(0, |g| match part {
        0 => g[1],
        1 | 2 => g[2],
        _ => g[3],
    });
    usize::from(worn.saturating_sub(1).min(2))
}

/// Which sound of `Event.Blocked`: blades, bare hands, or an arrow that a shield stops.
fn blocked(by: Option<[u8; 4]>, who: Option<[u8; 4]>) -> usize {
    match (by.map(weapon), who.map(weapon)) {
        (Some(BOW), _) => 2,
        (Some(FISTS), _) | (_, Some(FISTS)) => 1,
        _ => 0,
    }
}

/// The number in `lands.json` of an extraction map, or of a house in it that one stands at.
fn expedition(places: &[ff_terrain::Place], head: Place) -> usize {
    const HOUSES: [(&str, usize); 7] = [
        ("inn_yard", 9),
        ("toll_bridge", 10),
        ("customs_house", 11),
        ("winding_shed", 12),
        ("pump_house", 13),
        ("crystal_cathedral", 14),
        ("the_drowned_escapement", 15),
    ];
    let near = |p: &ff_terrain::Place| {
        let (x, z) = (p.x as f32 / 1000.0 - head[0], p.z as f32 / 1000.0 - head[2]);
        x * x + z * z < 30.0 * 30.0
    };
    let house = HOUSES.iter().find(|(name, _)| places.iter().any(|p| p.kind == *name && near(p)));
    let has = |name: &str| places.iter().any(|p| p.kind == name);
    let whole = match () {
        () if has("great_headframe") => 7,
        () if has("toll_bridge") => 8,
        () => 6,
    };
    house.map_or(whole, |h| h.1)
}

/// The number in `lands.json` of a place on the big map that one stands at.
fn at_place(places: &[ff_terrain::Place], head: Place) -> Option<usize> {
    // With how far each reaches, in metres.
    const PLACES: [(&str, f32); 10] = [
        ("town", 70.0),
        ("village", 35.0),
        ("ruin", 25.0),
        ("cave", 20.0),
        ("shrine", 20.0),
        ("wreck", 20.0),
        ("watchtower", 20.0),
        ("old_workshop", 25.0),
        ("raid_camp", 30.0),
        ("visitor_gate", 25.0),
    ];
    /// The extraction maps and their houses come before these.
    const FIRST: usize = 16;
    places.iter().find_map(|p| {
        let n = PLACES.iter().position(|(kind, _)| p.kind == *kind)?;
        let (x, z) = (p.x as f32 / 1000.0 - head[0], p.z as f32 / 1000.0 - head[2]);
        (x * x + z * z < PLACES[n].1 * PLACES[n].1).then_some(FIRST + n)
    })
}

/// Under a roof or an upper floor it sounds like a hall; under rock, like a cave.
fn room(client: &Client) -> Room {
    let feet = client.me().feet;
    let [x, y, z] = feet.map(|mm| mm as i32);
    let above = Box3 {
        low: Pos { x: x - 100, y: y + HEAD_MM, z: z - 100 },
        high: Pos { x: x + 100, y: y + ROOF_MM, z: z + 100 },
    };
    let mut covered = false;
    let map: &ff_terrain::Map = client.land();
    (map, client.building()).solids(&above, &mut |_| covered = true);
    let head = feet.map(|mm| (mm / 1000.0) as f32);
    let mine =
        map.blocks().spots.iter().any(|s| s.kind != "cache") && matches!(expedition(map.places(), head), 7 | 14 | 15);
    let rock = mine || at_place(map.places(), head) == Some(CAVE);
    match () {
        () if !covered => Room::Open,
        () if rock => Room::Cave,
        () => Room::Hall,
    }
}

/// Whose land the player stands on: 0 the wild, then the regions in their order.
fn region(client: &Client, head: Place) -> u8 {
    let [x, z] = [head[0], head[2]].map(|m| (m * 1000.0) as i32);
    client.land().land().home_of(x, z).map_or(0, |r| r as u8 + 1)
}

/// Whose steps can be heard.
#[doc(hidden)]
pub fn walkers(client: &Client) -> Vec<Walker> {
    let me = client.me();
    let walker = |key: u64, player: Option<PlayerId>, feet: [f64; 3], in_air: bool, own: bool, friend: bool| {
        let at = feet.map(|mm| (mm / 1000.0) as f32);
        // Armour is only known of those who have a weapon in the hand; the others wear cloth.
        let sword = client.swords().iter().find(|s| Some(s.player) == player);
        let armour = sword.map_or(0.0, |s| f32::from(s.gear[2].max(s.gear[3])) / 3.0);
        Walker { key, at, ground: ground(client, feet), in_air, armour, own, friend }
    };
    // Nobody walks as high above the road as those who sit on a cart.
    let sits = |feet: [f64; 3]| {
        client.carts().iter().any(|c| {
            let high = feet[1] - c.feet[1] - f64::from(ff_client_core::DECK_MM);
            (feet[0] - c.feet[0]).hypot(feet[2] - c.feet[2]) < 3500.0 && high.abs() < 300.0
        })
    };
    let rides = |player: PlayerId| client.vehicles().iter().any(|v| v.rider == Some(player));
    let on_foot = client.others().iter().filter(|o| !rides(o.player) && !sits(o.feet));
    // Only strangers turn the factory down, or it would swell with every step of the own team.
    let others = on_foot.map(|o| {
        walker(
            u64::from(o.player.0) + 1,
            Some(o.player),
            o.feet,
            o.moving.has(Moving::IN_AIR),
            false,
            o.team == client.team(),
        )
    });
    let own = me.riding.is_none().then(|| walker(0, client.player(), me.feet, !me.on_ground, true, true));
    own.into_iter().chain(others).collect()
}

/// Its place in the list `grounds` of the sounds: the kinds of the land in their order, then
/// gravel, wood and stone, which are built.
fn ground(client: &Client, feet: [f64; 3]) -> usize {
    const WATER: usize = 6;
    const WOOD: usize = 13;
    const SNOW: usize = 11;
    let [x, y, z] = feet.map(|mm| mm as i32);
    let land = client.land().land();
    let height = land.height(x, z);
    if y > height + 60 {
        WOOD
    } else if land.water(x, z).is_some_and(|w| w > y + 30) {
        WATER
    } else {
        let kind = land.ground(x, z) as usize;
        let snowed = client.content().season_look(client.moment().0)[2] >= SNOWED;
        // Grass, forest, heath and road.
        if snowed && matches!(kind, 0 | 1 | 2 | 5) {
            SNOW
        } else {
            kind
        }
    }
}

/// How much wood stands around, and the nearest water.
fn land(client: &Client, head: Place) -> Land {
    const FOREST: usize = 1;
    let land = client.land().land();
    let (mut trees, mut water, mut looked) = (0.0, None, 0.0);
    for ring in 0..4 {
        for n in 0..(ring * 8).max(1) {
            let turn = n as f32 / (ring * 8).max(1) as f32 * std::f32::consts::TAU;
            let away = ring as f32 * AROUND;
            let at = [head[0] + away * turn.sin(), 0.0, head[2] + away * turn.cos()];
            let (x, z) = ((at[0] * 1000.0) as i32, (at[2] * 1000.0) as i32);
            looked += 1.0;
            trees += f32::from(u8::from(land.ground(x, z) as usize == FOREST));
            let level = land.water(x, z).filter(|&w| w > land.height(x, z));
            // Rings go outwards, so the first is the nearest.
            water = water.or(level.map(|w| [at[0], w as f32 / 1000.0, at[2]]));
        }
    }
    Land { trees: (trees / looked * 2.0).min(1.0), water }
}

#[cfg(test)]
mod tests {
    use super::{blocked, expedition, struck};
    use ff_terrain::Place;

    #[test]
    fn a_blow_sounds_like_what_met() {
        let plate_legs = Some([0, 1, 2, 3]);
        assert_eq!([0, 1, 2, 3, 6].map(|part| struck(Some([0; 4]), plate_legs, part)), [0, 1, 1, 2, 2]);
        assert_eq!([4, 5].map(|with| struck(Some([with, 0, 0, 0]), plate_legs, 6)), [3, 4]);
        assert_eq!(struck(None, None, -1), 0);
        assert_eq!([0, 4, 5].map(|with| blocked(Some([with, 0, 0, 0]), Some([6, 0, 0, 0]))), [0, 1, 2]);
    }

    #[test]
    fn each_extraction_map_and_its_houses_have_their_sound() {
        let at = |kind: &str, x| Place { kind: kind.into(), x, z: 0 };
        let kings = [at("toll_bridge", 0), at("inn_yard", 200_000)];
        assert_eq!(expedition(&kings, [500.0, 0.0, 0.0]), 8);
        assert_eq!(expedition(&kings, [201.0, 0.0, 0.0]), 9);
        assert_eq!(expedition(&[at("great_headframe", 0)], [500.0, 0.0, 0.0]), 7);
        assert_eq!(expedition(&[at("sunken_abbey", 0)], [0.0; 3]), 6);
    }

    #[test]
    fn the_cave_keeps_its_number() {
        let book = ff_sound::Book::new().unwrap();
        assert_eq!(book.lands[super::CAVE].name, "cave");
    }

    #[test]
    fn places_of_the_big_map_have_their_sound() {
        let places =
            [Place { kind: "village".into(), x: 100_000, z: 0 }, Place { kind: "visitor_gate".into(), x: 0, z: 0 }];
        assert_eq!(super::at_place(&places, [130.0, 0.0, 0.0]), Some(17));
        assert_eq!(super::at_place(&places, [0.0; 3]), Some(25));
        assert_eq!(super::at_place(&places, [50.0, 0.0, 50.0]), None);
    }
}
