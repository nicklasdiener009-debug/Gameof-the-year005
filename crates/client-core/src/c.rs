//! The C interface. `include/ff_client.h` says what each part means; the structs here must
//! have the same fields in the same order (`tests/c_face.rs` compares them).
//!
//! The only place with unsafe code. Callers promise what the header says about pointers.
#![allow(unsafe_code)]

use crate::layout::c_structs;
use crate::{Client, Near, NearBelt, NearGood, NearMachine, NearStore, Note, Shape, State};
use ff_api::{BuildKind, DepositId, EntityId, Event, Ground, PlayerCommand, PortRef, Refusal, Stack, TeamId};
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

c_structs! {
    LAYOUT

    pub struct FfOpen {
        pub size: u32,
        pub team: u32,
        pub address: *const c_char,
        pub name: *const c_char,
        pub token: *const c_char,
    }

    #[derive(Clone, Copy, Default)]
    pub struct FfPos {
        pub x: i32,
        pub y: i32,
        pub z: i32,
    }

    #[derive(Clone, Copy, Default)]
    pub struct FfPoint {
        pub x: f64,
        pub y: f64,
        pub z: f64,
    }

    #[derive(Clone, Copy, Default)]
    pub struct FfPort {
        pub entity: u32,
        pub port: u32,
    }

    #[derive(Clone, Copy)]
    pub struct FfStack {
        pub item: i32,
        pub amount: u32,
    }

    pub struct FfWish {
        pub size: u32,
        pub what: u32,
        pub right: i32,
        pub forward: i32,
        pub turn: u32,
        pub jump: u32,
        pub sprint: u32,
        pub on: u32,
        pub entity: u32,
        pub list: u32,
        pub id: i32,
        pub amount: u32,
        pub pos: FfPos,
        pub from: FfPort,
        pub to: FfPort,
        pub via: *const FfPos,
        pub via_count: usize,
        pub item: i32,
    }

    #[derive(Default)]
    pub struct FfMe {
        pub player: i64,
        pub feet: FfPoint,
        pub speed: FfPoint,
        pub pos: FfPos,
        pub turn: u32,
        pub on_ground: u32,
    }

    pub struct FfBody {
        pub player: u32,
        pub turn: u32,
        pub moving: u32,
        pub reserved: u32,
        pub feet: FfPoint,
    }

    pub struct FfBuilt {
        pub entity: u32,
        pub team: u32,
        pub list: u32,
        pub id: i32,
        pub turn: u32,
        pub pos: FfPos,
        pub from: FfPort,
        pub to: FfPort,
        pub points: *const FfPos,
        pub point_count: usize,
    }

    pub struct FfNote {
        pub what: u32,
        pub number: u32,
        pub why: i32,
        pub player: u32,
        pub entity: u32,
        pub item: i32,
        pub amount: u32,
        pub reserved: u32,
        pub text: *const c_char,
    }

    pub struct FfFrame {
        pub size: u32,
        pub state: i32,
        pub ended: *const c_char,
        pub me: FfMe,
        pub bodies: *const FfBody,
        pub body_count: usize,
        pub built: *const FfBuilt,
        pub built_count: usize,
        pub gone: *const u32,
        pub gone_count: usize,
        pub notes: *const FfNote,
        pub note_count: usize,
        pub slots: *const FfStack,
        pub slot_count: usize,
        pub tick: u64,
        pub tick_part: f32,
        pub reserved: u32,
    }

    pub struct FfMachine {
        pub recipe: i32,
        pub on: u32,
        pub progress: i32,
        pub power: u32,
        pub state: u32,
    }

    pub struct FfOnBelt {
        pub item: i32,
        pub along: f32,
    }

    pub struct FfNear {
        pub size: u32,
        pub waiting: u32,
        pub tick: u64,
        pub tick_part: f32,
        pub reserved: u32,
        pub machines: *const NearMachine,
        pub machine_count: usize,
        pub stores: *const NearStore,
        pub store_count: usize,
        pub belts: *const NearBelt,
        pub belt_count: usize,
        pub goods: *const NearGood,
        pub good_count: usize,
    }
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
    near: Near,
    near_face: FfNear,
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

unsafe fn command(wish: *const FfWish) -> Option<PlayerCommand> {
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
        14 => PlayerCommand::Buy { market: entity, item: item(w.id)?, amount: w.amount },
        _ => return None,
    })
}

fn near_face(near: &Near) -> FfNear {
    FfNear {
        size: size_of::<FfNear>() as u32,
        waiting: near.waiting,
        tick: near.tick,
        tick_part: near.part,
        reserved: 0,
        machines: near.machines.as_ptr(),
        machine_count: near.machines.len(),
        stores: near.stores.as_ptr(),
        store_count: near.stores.len(),
        belts: near.belts.as_ptr(),
        belt_count: near.belts.len(),
        goods: near.goods.as_ptr(),
        good_count: near.goods.len(),
    }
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
            tick: 0,
            tick_part: 0.0,
            reserved: 0,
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
            near: Near::default(),
            near_face: near_face(&Near::default()),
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
        (f.tick, f.tick_part) = self.client.moment();
        (f.bodies, f.body_count) = (self.bodies.as_ptr(), self.bodies.len());
        (f.built, f.built_count) = (self.built.as_ptr(), self.built.len());
        (f.gone, f.gone_count) = (self.gone.as_ptr(), self.gone.len());
        (f.notes, f.note_count) = (self.notes.as_ptr(), self.notes.len());
        (f.slots, f.slot_count) = (self.slots.as_ptr(), self.slots.len());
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
                    BuildKind::Junction { id } => (4, id.0.into()),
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
    unsafe { with(client, 0, |c| command(wish).map_or(0, |command| c.client.send(command))) }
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
            let Some(command) = command(wish) else { return code(&Refusal::Invalid {}) };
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
pub unsafe extern "C" fn ff_near(client: *mut FfClient, middle: *const FfPoint, metres: f64) -> *const FfNear {
    unsafe {
        with(client, null(), |c| {
            // SAFETY: the caller passes a point or null.
            let Some(m) = middle.as_ref() else { return null() };
            c.near = c.client.near([m.x, m.y, m.z].map(|v| v * 1000.0), metres * 1000.0);
            c.near_face = near_face(&c.near);
            &c.near_face as *const FfNear
        })
    }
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
            let Some(view) = c.client.machine(EntityId(entity)) else { return code(&Refusal::NoSuchThing {}) };
            if !machine.is_null() {
                machine.write(FfMachine {
                    recipe: view.recipe.map_or(-1, |r| r.0.into()),
                    on: view.on.into(),
                    progress: view.progress.map_or(-1, i32::from),
                    power: view.power_pct.into(),
                    state: view.state as u32,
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
