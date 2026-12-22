//! The functions of `include/ff_game.h`, which need more than one of the crates in here.
//!
//! Callers promise what the header says about pointers.
#![allow(unsafe_code)]

use crate::draw::Drawing;
use ff_api::EntityId;
use ff_client_core::c::{ff_frame, with, FfClient};
use ff_drawing::{BatchHead, Good, Pile, Row};
use std::ffi::{c_char, CStr, CString};
use std::ptr::null;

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

/// # Safety
/// See the header.
#[no_mangle]
pub unsafe extern "C" fn ff_draw(client: *mut FfClient) -> *const FfDraw {
    // SAFETY: the caller passes a handle that is open, or null; its frame and what it points to
    // stay until the next update.
    let (built, gone): (Vec<_>, Vec<_>) = match unsafe { ff_frame(client).as_ref() } {
        Some(f) => unsafe {
            let built = (0..f.built_count).map(|n| EntityId((*f.built.add(n)).entity));
            (built.collect(), (0..f.gone_count).map(|n| EntityId(*f.gone.add(n))).collect())
        },
        None => return null(),
    };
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
    }
}
