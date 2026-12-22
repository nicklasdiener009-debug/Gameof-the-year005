//! The C interface. `include/ff_client.h` says what each part means; the structs here must
//! have the same fields in the same order (`tests/c/try.c` would notice).
//!
//! The only place with unsafe code. Callers promise what the header says about pointers.
#![allow(unsafe_code)]

use crate::{Client, Note, Shape, State};
use ff_animals::carts;
use ff_api::{
    BuildKind, DepositId, EntityId, Event, Ground, PlayerCommand, PortRef, Refusal, RouteStop, Stack, TeamId,
};
use ff_base::{Pos, Wire};
use ff_content::{ItemId, MachineId, RecipeId, StructureId, TransportId, UnlockId};
use ff_terrain::Map;
use std::ffi::{c_char, CStr, CString};
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::ptr::{null, null_mut};
use std::sync::Arc;

const VERSION: u32 = 1;
const BAD_CALL: i32 = -1;
/// More points than any line may have.
const MOST_VIA: usize = 1024;

#[repr(C)]
pub struct FfOpen {
    size: u32,
    team: u32,
    address: *const c_char,
    name: *const c_char,
    token: *const c_char,
}

#[repr(C)]
#[derive(Clone, Copy, Default)]
pub struct FfPos {
    x: i32,
    y: i32,
    z: i32,
}

#[repr(C)]
#[derive(Clone, Copy, Default)]
pub struct FfPoint {
    x: f64,
    y: f64,
    z: f64,
}

#[repr(C)]
#[derive(Clone, Copy, Default)]
pub struct FfPort {
    entity: u32,
    port: u32,
}

#[repr(C)]
#[derive(Clone, Copy)]
pub struct FfStack {
    item: i32,
    amount: u32,
}

#[repr(C)]
pub struct FfWish {
    size: u32,
    what: u32,
    right: i32,
    forward: i32,
    turn: u32,
    jump: u32,
    sprint: u32,
    on: u32,
    entity: u32,
    list: u32,
    id: i32,
    amount: u32,
    pos: FfPos,
    from: FfPort,
    to: FfPort,
    via: *const FfPos,
    via_count: usize,
    item: i32,
    stops: *const FfStop,
    stop_count: usize,
}

#[repr(C)]
pub struct FfStop {
    yard: u32,
    load: u32,
    only: i32,
    reserved: u32,
    via: *const FfPos,
    via_count: usize,
}

#[repr(C)]
#[derive(Default)]
pub struct FfMe {
    player: i64,
    feet: FfPoint,
    speed: FfPoint,
    pos: FfPos,
    turn: u32,
    on_ground: u32,
}

#[repr(C)]
pub struct FfBody {
    player: u32,
    turn: u32,
    moving: u32,
    reserved: u32,
    feet: FfPoint,
}

#[repr(C)]
pub struct FfVehicle {
    entity: u32,
    team: u32,
    id: i32,
    heading: u32,
    speed: f32,
    health: u32,
    down: u32,
    rider_away: u32,
    rider: i64,
    feet: FfPoint,
    pos: FfPos,
    reserved: u32,
}

#[repr(C)]
pub struct FfCart {
    entity: u32,
    team: u32,
    id: i32,
    heading: u32,
    speed: f32,
    waits: u32,
    route: u32,
    stop: u32,
    feet: FfPoint,
}

#[repr(C)]
pub struct FfRoute {
    entity: u32,
    reserved: u32,
    stops: *const FfStop,
    stop_count: usize,
}

#[repr(C)]
pub struct FfBuilt {
    entity: u32,
    team: u32,
    list: u32,
    id: i32,
    turn: u32,
    pos: FfPos,
    from: FfPort,
    to: FfPort,
    points: *const FfPos,
    point_count: usize,
}

#[repr(C)]
pub struct FfNote {
    what: u32,
    number: u32,
    why: i32,
    player: u32,
    entity: u32,
    item: i32,
    amount: u32,
    reserved: u32,
    text: *const c_char,
}

#[repr(C)]
pub struct FfFrame {
    size: u32,
    state: i32,
    ended: *const c_char,
    me: FfMe,
    bodies: *const FfBody,
    body_count: usize,
    built: *const FfBuilt,
    built_count: usize,
    gone: *const u32,
    gone_count: usize,
    notes: *const FfNote,
    note_count: usize,
    slots: *const FfStack,
    slot_count: usize,
    vehicles: *const FfVehicle,
    vehicle_count: usize,
    riding: u32,
    reserved: u32,
    carts: *const FfCart,
    cart_count: usize,
    routes: *const FfRoute,
    route_count: usize,
}

#[repr(C)]
pub struct FfMachine {
    recipe: i32,
    on: u32,
    progress: i32,
    power: u32,
}

#[repr(C)]
pub struct FfOnBelt {
    item: i32,
    along: f32,
}

/// The handle. Everything a frame points to lives here until the next update.
pub struct FfClient {
    client: Client,
    frame: FfFrame,
    ended: CString,
    bodies: Vec<FfBody>,
    built: Vec<FfBuilt>,
    /// The ways of all new lines. Moving one of these lists doesn't move its points.
    ways: Vec<Vec<FfPos>>,
    gone: Vec<u32>,
    notes: Vec<FfNote>,
    texts: Vec<CString>,
    slots: Vec<FfStack>,
    vehicles: Vec<FfVehicle>,
    carts: Vec<FfCart>,
    routes: Vec<FfRoute>,
    /// What `routes` point to.
    stops: Vec<Vec<FfStop>>,
    via: Vec<Vec<FfPos>>,
    /// Something went wrong inside. The handle can only be closed.
    broken: bool,
}

/// Does the work for a handle. No panic ever gets across the border: the handle is then
/// marked as broken and answers `bad` from there on.
unsafe fn with<T: Copy>(client: *mut FfClient, bad: T, work: impl FnOnce(&mut FfClient) -> T) -> T {
    // SAFETY: the caller passes a handle from `ff_open` that isn't closed or in use, or null.
    let Some(c) = (unsafe { client.as_mut() }) else { return bad };
    if c.broken {
        return bad;
    }
    catch_unwind(AssertUnwindSafe(|| work(c))).unwrap_or_else(|_| {
        c.broken = true;
        c.frame.state = 2;
        c.ended = text("a mistake inside the client core");
        c.frame.ended = c.ended.as_ptr();
        bad
    })
}

fn text(s: &str) -> CString {
    CString::new(s.replace('\0', "")).unwrap_or_default()
}

/// Copies as much as fits, and always ends with a zero.
unsafe fn write_text(s: &str, to: *mut c_char, size: usize) {
    if to.is_null() || size == 0 {
        return;
    }
    let mut end = s.len().min(size - 1);
    while !s.is_char_boundary(end) {
        end -= 1;
    }
    // SAFETY: the caller has `size` bytes at `to`; `end` is less.
    unsafe {
        std::ptr::copy_nonoverlapping(s.as_ptr().cast(), to, end);
        *to.add(end) = 0;
    }
}

unsafe fn read_text<'a>(from: *const c_char) -> Option<&'a str> {
    // SAFETY: the caller passes a text that ends with a zero, or null.
    (!from.is_null()).then(|| unsafe { CStr::from_ptr(from) })?.to_str().ok()
}

/// Copies up to `room` entries.
unsafe fn write_list<T>(list: impl Iterator<Item = T>, to: *mut T, room: usize) -> usize {
    let mut n = 0;
    for entry in list {
        if n < room && !to.is_null() {
            // SAFETY: the caller has room for `room` entries at `to`.
            unsafe { to.add(n).write(entry) };
        }
        n += 1;
    }
    n
}

fn stack(s: &Stack) -> FfStack {
    FfStack { item: s.item.0.into(), amount: s.amount }
}

fn pos(p: &Pos) -> FfPos {
    FfPos { x: p.x, y: p.y, z: p.z }
}

fn metres(mm: [f64; 3]) -> FfPoint {
    FfPoint { x: mm[0] / 1000.0, y: mm[1] / 1000.0, z: mm[2] / 1000.0 }
}

/// The numbers of the refusals are those of the encoding.
fn code(why: &Refusal) -> i32 {
    why.to_bytes().first().map_or(BAD_CALL, |b| i32::from(*b))
}

unsafe fn command(client: &Client, wish: *const FfWish) -> Option<PlayerCommand> {
    // SAFETY: the caller passes a wish whose first field says how large it is, or null.
    if wish.is_null() || unsafe { (*wish).size } as usize != size_of::<FfWish>() {
        return None;
    }
    let w = unsafe { &*wish };
    let entity = EntityId(w.entity);
    let id = u16::try_from(w.id);
    let item = |id: i32| u16::try_from(id).ok().map(ItemId);
    let at = |p: &FfPos| Pos::new(p.x, p.y, p.z);
    let port = |p: &FfPort| Some(PortRef { entity: EntityId(p.entity), port: p.port.try_into().ok()? });
    let axis = |v: i32| v.clamp(-127, 127) as i8;
    Some(match w.what {
        1 => PlayerCommand::Move {
            right: axis(w.right),
            forward: axis(w.forward),
            turn: w.turn as u16,
            jump: w.jump != 0,
            sprint: w.sprint != 0,
        },
        2 => {
            let id = id.ok()?;
            let kind = match w.list {
                3 => BuildKind::Machine { id: MachineId(id) },
                4 if ff_animals::is_mount(client.content(), TransportId(id)) => {
                    BuildKind::Vehicle { id: TransportId(id) }
                }
                4 => BuildKind::Junction { id: TransportId(id) },
                5 => BuildKind::Structure { id: StructureId(id) },
                _ => return None,
            };
            PlayerCommand::Place { kind, pos: at(&w.pos), turn: (w.turn % 4) as u8 }
        }
        3 => {
            if w.via_count > MOST_VIA || (w.via.is_null() && w.via_count > 0) {
                return None;
            }
            let via = match w.via_count {
                0 => vec![],
                // SAFETY: the caller has `via_count` points at `via`.
                n => unsafe { std::slice::from_raw_parts(w.via, n) }.iter().map(at).collect(),
            };
            PlayerCommand::PlaceLine { kind: TransportId(id.ok()?), from: port(&w.from)?, to: port(&w.to)?, via }
        }
        4 => PlayerCommand::Remove { entity },
        5 if w.id < 0 => PlayerCommand::SetRecipe { entity, recipe: None },
        5 => PlayerCommand::SetRecipe { entity, recipe: Some(RecipeId(id.ok()?)) },
        6 => PlayerCommand::SetSwitch { entity, on: w.on != 0 },
        7 => PlayerCommand::Take { entity, item: item(w.id)?, amount: w.amount },
        8 => PlayerCommand::Put { entity, item: item(w.id)?, amount: w.amount },
        9 => PlayerCommand::Mine { deposit: DepositId(id.ok()?) },
        10 => PlayerCommand::CraftByHand { recipe: RecipeId(id.ok()?), times: w.amount.try_into().ok()? },
        11 => PlayerCommand::GiveForUnlock { unlock: UnlockId(id.ok()?), item: item(w.item)?, amount: w.amount },
        12 => PlayerCommand::GiveForStage { item: item(w.id)?, amount: w.amount },
        13 => PlayerCommand::Sell { market: entity, item: item(w.id)?, amount: w.amount },
        30 => PlayerCommand::Mount { entity },
        31 => PlayerCommand::Dismount {},
        32 => {
            if w.stop_count > carts::MOST_STOPS || (w.stops.is_null() && w.stop_count > 0) {
                return None;
            }
            let mut stops = Vec::new();
            for i in 0..w.stop_count {
                // SAFETY: the caller has `stop_count` stops at `stops`, each with its points.
                let s = unsafe { &*w.stops.add(i) };
                if s.via_count > carts::MOST_VIA || (s.via.is_null() && s.via_count > 0) {
                    return None;
                }
                let via = match s.via_count {
                    0 => vec![],
                    n => unsafe { std::slice::from_raw_parts(s.via, n) }.iter().map(at).collect(),
                };
                let only = if s.only < 0 { None } else { Some(item(s.only)?) };
                stops.push(RouteStop { yard: EntityId(s.yard), load: s.load != 0, only, via });
            }
            PlayerCommand::SetRoute { route: (w.entity != 0).then_some(entity), stops }
        }
        33 => PlayerCommand::AssignCart { route: entity, kind: TransportId(id.ok()?) },
        14 => PlayerCommand::Buy { market: entity, item: item(w.id)?, amount: w.amount },
        _ => return None,
    })
}

impl FfClient {
    fn new(client: Client) -> Self {
        let frame = FfFrame {
            size: size_of::<FfFrame>() as u32,
            state: 0,
            ended: null(),
            me: FfMe { player: -1, ..FfMe::default() },
            bodies: null(),
            body_count: 0,
            built: null(),
            built_count: 0,
            gone: null(),
            gone_count: 0,
            notes: null(),
            note_count: 0,
            slots: null(),
            slot_count: 0,
            vehicles: null(),
            vehicle_count: 0,
            riding: 0,
            reserved: 0,
            carts: null(),
            cart_count: 0,
            routes: null(),
            route_count: 0,
        };
        let mut new = Self {
            client,
            frame,
            ended: CString::default(),
            bodies: vec![],
            built: vec![],
            ways: vec![],
            gone: vec![],
            notes: vec![],
            texts: vec![],
            slots: vec![],
            vehicles: vec![],
            carts: vec![],
            routes: vec![],
            stops: vec![],
            via: vec![],
            broken: false,
        };
        new.fill();
        new
    }

    /// Makes the frame anew.
    fn fill(&mut self) {
        self.built.clear();
        self.ways.clear();
        self.gone.clear();
        self.notes.clear();
        self.texts.clear();
        for note in self.client.notes() {
            self.note(note);
        }
        let other = |o: &crate::Other| FfBody {
            player: o.player.0,
            turn: o.turn.into(),
            moving: o.moving.to_bytes().first().copied().unwrap_or(0).into(),
            reserved: 0,
            feet: metres(o.feet),
        };
        self.bodies = self.client.others().iter().map(other).collect();
        let empty = FfStack { item: -1, amount: 0 };
        self.slots = self.client.slots().iter().map(|s| s.as_ref().map_or(empty, stack)).collect();

        let vehicle = |v: &crate::Vehicle| FfVehicle {
            entity: v.entity.0,
            team: v.team.0.into(),
            id: v.kind.0.into(),
            heading: v.heading.into(),
            speed: v.speed as f32 / 1000.0,
            health: v.health_pct.into(),
            down: v.down.into(),
            rider_away: v.rider_away.into(),
            rider: v.rider.map_or(-1, |p| p.0.into()),
            feet: metres(v.feet),
            pos: pos(&v.pos),
            reserved: 0,
        };
        self.vehicles = self.client.vehicles().iter().map(vehicle).collect();

        let cart = |c: &crate::Cart| FfCart {
            entity: c.entity.0,
            team: c.team.0.into(),
            id: c.kind.0.into(),
            heading: c.heading.into(),
            speed: c.speed as f32 / 1000.0,
            waits: c.waits.into(),
            route: c.trip.as_ref().map_or(0, |t| t.route.0),
            stop: c.trip.as_ref().map_or(0, |t| t.stop.into()),
            feet: metres(c.feet),
        };
        self.carts = self.client.carts().iter().map(cart).collect();
        (self.routes, self.stops, self.via) = (vec![], vec![], vec![]);
        for (entity, stops) in self.client.routes() {
            let mut list = vec![];
            for s in stops {
                // The points stay where they are when the outer list grows.
                let via: Vec<FfPos> = s.via.iter().map(pos).collect();
                list.push(FfStop {
                    yard: s.yard.0,
                    load: s.load.into(),
                    only: s.only.map_or(-1, |i| i.0.into()),
                    reserved: 0,
                    via: via.as_ptr(),
                    via_count: via.len(),
                });
                self.via.push(via);
            }
            self.routes.push(FfRoute { entity: entity.0, reserved: 0, stops: list.as_ptr(), stop_count: list.len() });
            self.stops.push(list);
        }

        let me = self.client.me();
        let f = &mut self.frame;
        f.me = FfMe {
            player: me.player.map_or(-1, |p| p.0.into()),
            feet: metres(me.feet),
            speed: metres([me.speed.x.into(), me.speed.y.into(), me.speed.z.into()]),
            pos: pos(&me.pos),
            turn: me.turn.into(),
            on_ground: me.on_ground.into(),
        };
        (f.state, f.ended) = match self.client.state() {
            State::Connecting => (0, null()),
            State::Playing => (1, null()),
            State::Ended(why) => {
                self.ended = text(why);
                (2, self.ended.as_ptr())
            }
        };
        (f.bodies, f.body_count) = (self.bodies.as_ptr(), self.bodies.len());
        (f.built, f.built_count) = (self.built.as_ptr(), self.built.len());
        (f.gone, f.gone_count) = (self.gone.as_ptr(), self.gone.len());
        (f.notes, f.note_count) = (self.notes.as_ptr(), self.notes.len());
        (f.slots, f.slot_count) = (self.slots.as_ptr(), self.slots.len());
        (f.vehicles, f.vehicle_count) = (self.vehicles.as_ptr(), self.vehicles.len());
        (f.carts, f.cart_count) = (self.carts.as_ptr(), self.carts.len());
        (f.routes, f.route_count) = (self.routes.as_ptr(), self.routes.len());
        f.riding = me.riding.map_or(0, |e| e.0);
    }

    fn note(&mut self, note: Note) {
        let mut new =
            FfNote { what: 0, number: 0, why: 0, player: 0, entity: 0, item: -1, amount: 0, reserved: 0, text: null() };
        match note {
            Note::Built { entity, team, shape } => return self.new_thing(entity, team, &shape),
            Note::Gone { entity } => {
                // Came and went within one update: nobody has to hear of it.
                let before = self.built.len();
                self.built.retain(|b| b.entity != entity.0);
                if self.built.len() == before {
                    self.gone.push(entity.0);
                }
                return;
            }
            Note::Done { number } => (new.what, new.number) = (1, number),
            Note::Refused { number, why } => (new.what, new.number, new.why) = (2, number, code(&why)),
            Note::Event(event) => match event {
                Event::Joined { player, name, .. } => {
                    self.texts.push(text(&name));
                    let name = self.texts.last().map_or(null(), |t| t.as_ptr());
                    (new.what, new.player, new.text) = (3, player.0, name);
                }
                Event::Left { player } => (new.what, new.player) = (4, player.0),
                Event::Placed { entity, by, .. } => (new.what, new.entity, new.player) = (5, entity.0, by.0),
                Event::Removed { entity, by, .. } => (new.what, new.entity, new.player) = (6, entity.0, by.0),
                Event::GotItems { item, amount } => (new.what, new.item, new.amount) = (7, item.0.into(), amount),
                Event::Crafted { item, amount } => (new.what, new.item, new.amount) = (8, item.0.into(), amount),
                Event::Unlocked { unlock } => (new.what, new.item) = (9, unlock.0.into()),
                Event::StageReached { stage } => (new.what, new.item) = (10, stage.0.into()),
                Event::Finished {} => new.what = 11,
                Event::HorseDown { entity, thrown } => {
                    (new.what, new.entity, new.amount) = (40, entity.0, thrown.is_some().into());
                    new.player = thrown.map_or(0, |p| p.0);
                }
                Event::HorseUp { entity } => (new.what, new.entity) = (41, entity.0),
                Event::RouteSet { route, by } => (new.what, new.entity, new.player) = (42, route.0, by.0),
                Event::RouteGone { route, by } => (new.what, new.entity, new.player) = (43, route.0, by.0),
            },
        }
        self.notes.push(new);
    }

    fn new_thing(&mut self, entity: EntityId, team: TeamId, shape: &Shape) {
        let mut new = FfBuilt {
            entity: entity.0,
            team: team.0.into(),
            list: 4,
            id: 0,
            turn: 0,
            pos: FfPos::default(),
            from: FfPort::default(),
            to: FfPort::default(),
            points: null(),
            point_count: 0,
        };
        match shape {
            Shape::Block { kind, pos: at, turn } => {
                (new.list, new.id) = match kind {
                    BuildKind::Machine { id } => (3, id.0.into()),
                    BuildKind::Junction { id } | BuildKind::Vehicle { id } => (4, id.0.into()),
                    BuildKind::Structure { id } => (5, id.0.into()),
                };
                (new.pos, new.turn) = (pos(at), (*turn).into());
            }
            Shape::Line { kind, from, to, points } => {
                let port = |p: &PortRef| FfPort { entity: p.entity.0, port: p.port.into() };
                (new.id, new.from, new.to) = (kind.0.into(), port(from), port(to));
                let way: Vec<FfPos> = points.iter().map(pos).collect();
                (new.points, new.point_count) = (way.as_ptr(), way.len());
                self.ways.push(way);
            }
        }
        self.built.push(new);
    }
}

#[no_mangle]
pub extern "C" fn ff_version() -> u32 {
    VERSION
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_open(version: u32, how: *const FfOpen, why: *mut c_char, why_size: usize) -> *mut FfClient {
    let start = || -> Result<Client, String> {
        // SAFETY: the caller passes a struct whose first field says how large it is, or null.
        if version != VERSION || how.is_null() || unsafe { (*how).size } as usize != size_of::<FfOpen>() {
            return Err("the header and the library do not belong together".into());
        }
        let how = unsafe { &*how };
        let content = Arc::new(crate::content()?);
        if how.address.is_null() {
            return Ok(Client::offline(content));
        }
        // SAFETY: the caller passes texts that end with a zero.
        let texts = unsafe { (read_text(how.address), read_text(how.name), read_text(how.token)) };
        let (Some(address), Some(name), Some(token)) = texts else {
            return Err("address, name or token is missing".into());
        };
        let land = Arc::new(Map::test_map(&content));
        let team = TeamId(how.team.try_into().map_err(|_| "there is no such team")?);
        Client::connect(content, land, address, name, team, token)
    };
    let made = catch_unwind(AssertUnwindSafe(|| start().map(|c| Box::new(FfClient::new(c)))));
    match made.unwrap_or_else(|_| Err("a mistake inside the client core".into())) {
        Ok(client) => Box::into_raw(client),
        Err(text) => {
            // SAFETY: the caller has `why_size` bytes at `why`, or passes null.
            unsafe { write_text(&text, why, why_size) };
            null_mut()
        }
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_close(client: *mut FfClient) {
    if !client.is_null() {
        // SAFETY: the handle comes from `ff_open` and is closed only once.
        let client = unsafe { Box::from_raw(client) };
        let _ = catch_unwind(AssertUnwindSafe(|| drop(client)));
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_send(client: *mut FfClient, wish: *const FfWish) -> u32 {
    unsafe { with(client, 0, |c| command(&c.client, wish).map_or(0, |command| c.client.send(command))) }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_can(
    client: *mut FfClient,
    wish: *const FfWish,
    cost: *mut FfStack,
    room: usize,
    count: *mut usize,
) -> i32 {
    unsafe {
        with(client, BAD_CALL, |c| {
            let Some(command) = command(&c.client, wish) else { return code(&Refusal::Invalid {}) };
            let (answer, parts) = match c.client.can(&command) {
                Ok(parts) => (0, parts),
                Err(why) => (code(&why), vec![]),
            };
            let parts = parts.iter().map(|&(item, amount)| stack(&Stack { item, amount }));
            let n = write_list(parts, cost, room);
            if let Some(count) = count.as_mut() {
                *count = n;
            }
            answer
        })
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_update(client: *mut FfClient, microseconds: u64) {
    unsafe {
        with(client, (), |c| {
            c.client.update(microseconds);
            c.fill();
        })
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_frame(client: *mut FfClient) -> *const FfFrame {
    // Also a broken one has a frame: it says that it is over.
    unsafe { client.as_ref() }.map_or(null(), |c| &c.frame)
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_machine(
    client: *mut FfClient,
    entity: u32,
    machine: *mut FfMachine,
    inside: *mut FfStack,
    room: usize,
    count: *mut usize,
) -> i32 {
    unsafe {
        with(client, BAD_CALL, |c| {
            let vehicle = c.client.vehicles().iter().find(|v| v.entity.0 == entity).map(|v| v.luggage.clone());
            let load = |t: &ff_protocol::CartTrip| {
                t.luggage.iter().map(|&(item, amount)| Stack { item, amount }).collect::<Vec<Stack>>()
            };
            let cart = c.client.carts().iter().find(|v| v.entity.0 == entity).map(|v| v.trip.as_ref().map(load));
            if let Some(luggage) = vehicle.or(cart) {
                let Some(luggage) = luggage else { return code(&Refusal::NotYours {}) };
                if !machine.is_null() {
                    machine.write(FfMachine { recipe: -1, on: 1, progress: -1, power: 0 });
                }
                let n = write_list(luggage.iter().map(stack), inside, room);
                if let Some(count) = count.as_mut() {
                    *count = n;
                }
                return 0;
            }
            let Some(view) = c.client.machine(EntityId(entity)) else { return code(&Refusal::NoSuchThing {}) };
            if !machine.is_null() {
                machine.write(FfMachine {
                    recipe: view.recipe.map_or(-1, |r| r.0.into()),
                    on: view.on.into(),
                    progress: view.progress.map_or(-1, i32::from),
                    power: view.power_pct.into(),
                });
            }
            let n = write_list(view.inside.iter().map(stack), inside, room);
            if let Some(count) = count.as_mut() {
                *count = n;
            }
            0
        })
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_belt(client: *mut FfClient, entity: u32, items: *mut FfOnBelt, room: usize) -> usize {
    unsafe {
        with(client, 0, |c| {
            let list = c.client.belt(EntityId(entity));
            write_list(list.iter().map(|i| FfOnBelt { item: i.item.0.into(), along: i.along }), items, room)
        })
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_height(client: *mut FfClient, x: i32, z: i32) -> i32 {
    unsafe { with(client, 0, |c| c.client.land().height(x, z)) }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_find(client: *mut FfClient, list: u32, id: *const c_char) -> i32 {
    unsafe {
        with(client, -1, |c| {
            let Some(id) = read_text(id) else { return -1 };
            let names = c.client.names(list);
            names.iter().position(|n| *n == id).map_or(-1, |i| i as i32)
        })
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_name(
    client: *mut FfClient,
    list: u32,
    number: i32,
    text: *mut c_char,
    size: usize,
) -> usize {
    unsafe {
        with(client, 0, |c| {
            let names = c.client.names(list);
            let name = usize::try_from(number).ok().and_then(|n| names.get(n)).copied().unwrap_or("");
            write_text(name, text, size);
            name.len()
        })
    }
}
