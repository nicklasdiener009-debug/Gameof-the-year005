//! The functions of `include/ff_game.h`, which need more than one of the crates in here.
//!
//! Callers promise what the header says about pointers.
#![allow(unsafe_code)]

use crate::cover::{cover, FfCover};
use crate::draw::Drawing;
use crate::real::{Known, Real};
use crate::sound::{Hears, Listening};
use crate::weather::{weather, FfWeather};
use ff_api::EntityId;
use ff_client_core::c::{ff_frame, with, write_text, FfClient, FfPoint};
use ff_drawing::{BatchHead, Good, Moved, Pile, Row};
use ff_menus::c::{start, FfmMenus};
use ff_menus::Door;
use ff_sound::{Head, Speaker, Volumes};
use serde_json::Value;
use std::cell::RefCell;
use std::ffi::{c_char, CStr, CString};
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::ptr::{null, null_mut};
use std::sync::Arc;

const BAD_CALL: i32 = -1;
const NO_SUCH_THING: i32 = 1;

/// The same fields as in `ff_draw.h`.
#[repr(C)]
pub struct FfDraw {
    size: u32,
    clock: f32,
    batches: *const BatchHead,
    batch_count: usize,
    rows: *const Row,
    row_count: usize,
    piles: *const Pile,
    pile_count: usize,
    goods: *const Good,
    good_count: usize,
    moved: *const Moved,
    moved_count: usize,
}

/// What this library keeps with a running game.
struct Guest {
    drawing: Drawing,
    face: FfDraw,
    missing: CString,
}

fn guest(client: &mut FfClient) -> Option<&mut Guest> {
    client.guest.as_mut()?.downcast_mut()
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_prepare(
    client: *mut FfClient,
    text: *const c_char,
    why: *mut c_char,
    why_size: usize,
) -> i32 {
    // SAFETY: the caller passes a text that ends with a zero, or null.
    let text = (!text.is_null()).then(|| unsafe { CStr::from_ptr(text) });
    let mut done = Err("a mistake inside the library, or no game".to_owned());
    // SAFETY: the caller passes a handle that is open, or null.
    unsafe {
        with(client, (), |c| {
            let text = text.and_then(|t| t.to_str().ok()).ok_or("the text can't be read".to_owned());
            done = text.and_then(|t| crate::prepare(&mut c.client, t));
        })
    };
    let Err(wrong) = done else { return 0 };
    // SAFETY: the caller has `why_size` bytes at `why`, or passes null.
    unsafe { write_text(&wrong, why, why_size) };
    BAD_CALL
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_draw_models(client: *mut FfClient, marks: *const c_char) -> i32 {
    // SAFETY: the caller passes a text that ends with a zero, or null.
    let marks = (!marks.is_null()).then(|| unsafe { CStr::from_ptr(marks) });
    let Some(drawing) = marks.and_then(|m| m.to_str().ok()).and_then(|m| Drawing::new(m).ok()) else {
        return BAD_CALL;
    };
    // SAFETY: the caller passes a handle that is open, or null.
    unsafe {
        with(client, BAD_CALL, |c| {
            c.guest = Some(Box::new(Guest { drawing, face: empty(), missing: CString::default() }));
            0
        })
    }
}

/// What was built and what is gone since the last update.
///
/// # Safety
/// The handle is open, or null.
unsafe fn news(client: *mut FfClient) -> Option<(Vec<EntityId>, Vec<EntityId>)> {
    // SAFETY: the frame and what it points to stay until the next update.
    unsafe {
        let f = ff_frame(client).as_ref()?;
        let built = (0..f.built_count).map(|n| EntityId((*f.built.add(n)).entity)).collect();
        Some((built, (0..f.gone_count).map(|n| EntityId(*f.gone.add(n))).collect()))
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_draw(client: *mut FfClient) -> *const FfDraw {
    // SAFETY: the caller passes a handle that is open, or null.
    let Some((built, gone)) = (unsafe { news(client) }) else { return null() };
    // SAFETY: as above.
    unsafe {
        with(client, null(), |c| {
            // Taken out for the moment, because it looks at the client.
            let Some(mut kept) = c.guest.take() else { return null() };
            let mut face = null();
            if let Some(g) = kept.downcast_mut::<Guest>() {
                let t = g.drawing.show(&c.client, &built, &gone);
                g.face = FfDraw {
                    clock: t.clock,
                    batches: t.batches.as_ptr(),
                    batch_count: t.batches.len(),
                    rows: t.rows.as_ptr(),
                    row_count: t.rows.len(),
                    piles: t.piles.as_ptr(),
                    pile_count: t.piles.len(),
                    goods: t.goods.as_ptr(),
                    good_count: t.goods.len(),
                    moved: t.moved.as_ptr(),
                    moved_count: t.moved.len(),
                    ..empty()
                };
                face = &raw const g.face;
            }
            c.guest = Some(kept);
            face
        })
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_draw_raise(client: *mut FfClient, entity: u32, metres: f32) -> i32 {
    // SAFETY: the caller passes a handle that is open, or null.
    unsafe {
        with(client, BAD_CALL, |c| {
            if c.client.building().get(EntityId(entity)).is_none() {
                return NO_SUCH_THING;
            }
            let Some(g) = guest(c) else { return BAD_CALL };
            g.drawing.raise(EntityId(entity), (metres >= 0.0).then_some(metres));
            0
        })
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_draw_missing(client: *mut FfClient) -> *const c_char {
    // SAFETY: the caller passes a handle that is open, or null.
    unsafe {
        with(client, null(), |c| {
            let Some(g) = guest(c) else { return null() };
            let Some(name) = g.drawing.missing().and_then(|n| CString::new(n).ok()) else { return null() };
            g.missing = name;
            g.missing.as_ptr()
        })
    }
}

fn empty() -> FfDraw {
    FfDraw {
        size: size_of::<FfDraw>() as u32,
        clock: 0.0,
        batches: null(),
        batch_count: 0,
        rows: null(),
        row_count: 0,
        piles: null(),
        pile_count: 0,
        goods: null(),
        good_count: 0,
        moved: null(),
        moved_count: 0,
    }
}

/// The game's side of the sound.
pub struct FfSound(Listening);

/// The sound card's side.
pub struct FfSpeaker(Speaker);

/// The same fields as in the header.
#[repr(C)]
#[derive(Clone, Copy)]
pub struct FfHears {
    size: u32,
    seconds: f32,
    eye: FfPoint,
    turn: f32,
    wind: f32,
    night: f32,
    /// All, people, factory, around, menus.
    volumes: [f32; 5],
}

/// Lets no panic out to the engine.
fn calm<T>(bad: T, work: impl FnOnce() -> T) -> T {
    catch_unwind(AssertUnwindSafe(work)).unwrap_or(bad)
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_sound_open(speaker: *mut *mut FfSpeaker) -> *mut FfSound {
    if speaker.is_null() {
        return null_mut();
    }
    let Some((game, card)) = calm(None, || Listening::new().ok()) else { return null_mut() };
    // SAFETY: the caller gives a place for the second handle.
    unsafe { *speaker = Box::into_raw(Box::new(FfSpeaker(card))) };
    Box::into_raw(Box::new(FfSound(game)))
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_sound_hear(sound: *mut FfSound, client: *mut FfClient, now: *const FfHears) -> i32 {
    // SAFETY: the caller passes handles that are open, or null, and `now` with its size.
    let (Some(sound), Some(now)) = (unsafe { (sound.as_mut(), now.as_ref()) }) else { return BAD_CALL };
    // SAFETY: as above.
    let Some((built, gone)) = (unsafe { news(client) }) else { return BAD_CALL };
    let whole = |x: f32| if x.is_finite() { x } else { 0.0 };
    let share = |x: f32| whole(x).clamp(0.0, 1.0);
    let eye = [now.eye.x, now.eye.y, now.eye.z].map(|v| whole(v as f32));
    let [all, people, factory, around, menus] = now.volumes.map(share);
    let hears = Hears {
        seconds: whole(now.seconds),
        head: Head { at: eye, turn: whole(now.turn) },
        wind: share(now.wind),
        night: share(now.night),
        volumes: Volumes { all, people, factory, around, menus },
    };
    if now.size as usize != size_of::<FfHears>() {
        return BAD_CALL;
    }
    // SAFETY: as above.
    unsafe {
        with(client, BAD_CALL, |c| {
            let kept = c.guest.as_ref().and_then(|g| g.downcast_ref::<Guest>());
            sound.0.hear(&c.client, kept.map(|g| &g.drawing), &built, &gone, &hears);
            0
        })
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_sound_play(
    sound: *mut FfSound,
    name: *const c_char,
    at: *const FfPoint,
    strength: f32,
) -> i32 {
    // SAFETY: the caller passes an open handle, a text that ends with a zero, and a place, or null.
    let (sound, at) = unsafe { (sound.as_mut(), at.as_ref()) };
    let (Some(sound), false) = (sound, name.is_null()) else { return BAD_CALL };
    // SAFETY: as above.
    let Ok(name) = (unsafe { CStr::from_ptr(name) }).to_str() else { return BAD_CALL };
    let at = at.map(|p| [p.x, p.y, p.z].map(|v| v as f32));
    if !strength.is_finite() || at.is_some_and(|p| p.iter().any(|v| !v.is_finite())) {
        return BAD_CALL;
    }
    calm(BAD_CALL, || if sound.0.play(name, at, strength.clamp(0.0, 4.0)) { 0 } else { NO_SUCH_THING })
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_speaker_fill(speaker: *mut FfSpeaker, samples: *mut f32, frames: u32) {
    if samples.is_null() {
        return;
    }
    // SAFETY: the caller gives room for two samples per frame.
    let out = unsafe {
        samples.write_bytes(0, frames as usize * 2);
        std::slice::from_raw_parts_mut(samples, frames as usize * 2)
    };
    // SAFETY: the caller passes a handle that is open, or null, and used by one thread.
    if let Some(speaker) = unsafe { speaker.as_mut() } {
        calm((), || speaker.0.fill(out));
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_sound_close(sound: *mut FfSound) {
    if !sound.is_null() {
        // SAFETY: it comes from `ff_sound_open` and is closed only once.
        drop(unsafe { Box::from_raw(sound) });
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_speaker_close(speaker: *mut FfSpeaker) {
    if !speaker.is_null() {
        // SAFETY: it comes from `ff_sound_open` and is closed only once.
        drop(unsafe { Box::from_raw(speaker) });
    }
}

/// The running game behind the menus.
struct GameDoor {
    client: *mut FfClient,
    known: RefCell<Known>,
}

impl GameDoor {
    fn open(&self, act: impl FnOnce(&mut Real) -> Value) -> Value {
        let mut answer = Value::Null;
        let mut known = self.known.borrow_mut();
        // SAFETY: the caller of `ffm_open_game` promised that the game outlives the menus and is
        // used by the same thread.
        unsafe { with(self.client, (), |c| answer = act(&mut known.door(&mut c.client))) };
        answer
    }
}

impl Door for GameDoor {
    fn ask(&self, question: &Value) -> Value {
        self.open(|door| door.ask(question))
    }

    fn land(&self) -> Option<Arc<ff_menus::relief::Shape>> {
        let mut land = None;
        self.open(|door| {
            land = door.land();
            Value::Null
        });
        land
    }

    fn send(&mut self, wish: &Value) -> Value {
        self.open(|door| door.send(wish))
    }

    fn refused(&mut self) -> Vec<String> {
        // SAFETY: as above; the frame and its notes stay until the next update.
        let answered: Vec<(u32, u32, i32)> = unsafe {
            let Some(f) = ff_frame(self.client).as_ref() else { return vec![] };
            (0..f.note_count).map(|n| &*f.notes.add(n)).map(|n| (n.what, n.number, n.why)).collect()
        };
        let known = self.known.get_mut();
        let ours =
            answered.into_iter().filter(|(what, number, _)| matches!(*what, DONE | REFUSED) && known.sent(*number));
        ours.filter(|(what, ..)| *what == REFUSED).map(|(.., why)| word(why).to_owned()).collect()
    }
}

/// `FfNote.what` of an answer to a wish.
const DONE: u32 = 1;
const REFUSED: u32 = 2;

/// The words of the menus for the answers in `ff_client.h`.
fn word(why: i32) -> &'static str {
    match why {
        1 => "no_such_thing",
        2 => "too_far",
        3 => "not_yours",
        4 => "not_unlocked",
        5 => "not_enough_items",
        6 => "no_room",
        13 => "not_possible_here",
        14 => "busy",
        _ => "other",
    }
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ffm_open_game(version: u32, client: *mut FfClient) -> *mut FfmMenus {
    if client.is_null() {
        return null_mut();
    }
    start(version, || Some(Box::new(GameDoor { client, known: RefCell::new(Known::new("en").ok()?) })))
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_weather(client: *mut FfClient, held: *const c_char, out: *mut FfWeather) -> i32 {
    // SAFETY: the caller passes a text that ends with a zero, or null.
    let held = if held.is_null() { Ok("") } else { unsafe { CStr::from_ptr(held) }.to_str() };
    // SAFETY: the caller passes a place with its size filled in, or null.
    if out.is_null() || unsafe { (&raw const (*out).size).read() } as usize != size_of::<FfWeather>() {
        return BAD_CALL;
    }
    // SAFETY: it is as large as it says.
    let (Ok(held), Some(out)) = (held, unsafe { out.as_mut() }) else { return BAD_CALL };
    // SAFETY: the caller passes a handle that is open, or null.
    let made = unsafe { with(client, None, |c| weather(c.client.moment().0, held).ok()) };
    made.map_or(BAD_CALL, |w| {
        *out = w;
        0
    })
}

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_cover(client: *mut FfClient, about: *mut FfCover, heights: *mut f32) -> i32 {
    // SAFETY: the caller passes a place with its size filled in, or null.
    let Some(about) = (unsafe { about.as_mut() }) else { return BAD_CALL };
    if about.size as usize != size_of::<FfCover>() || !about.fits() || heights.is_null() {
        return BAD_CALL;
    }
    // SAFETY: the caller has room for `cells` times `cells`, and `fits` keeps that small.
    let heights = unsafe { std::slice::from_raw_parts_mut(heights, about.cells as usize * about.cells as usize) };
    // SAFETY: the caller passes a handle that is open, or null.
    unsafe {
        with(client, BAD_CALL, |c| {
            // Both parts of the client at once, so not with `guest`.
            let Some(g) = c.guest.as_ref().and_then(|g| g.downcast_ref::<Guest>()) else { return BAD_CALL };
            cover(&g.drawing, &c.client, about, heights);
            0
        })
    }
}
