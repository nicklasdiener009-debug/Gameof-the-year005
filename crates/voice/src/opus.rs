//! The only place that calls the Opus library, which has the interface of the C one.
#![allow(unsafe_code)]

use crate::{MOST_BYTES, PIECE, RATE};
use std::ptr::null;
use unsafe_libopus::{
    opus_decode_float, opus_decoder_create, opus_decoder_destroy, opus_encode_float, opus_encoder_create,
    opus_encoder_ctl, opus_encoder_destroy, OpusDecoder, OpusEncoder,
};

/// `OPUS_APPLICATION_VOIP`: made for speech.
const FOR_SPEECH: i32 = 2048;
/// What is set, by the numbers of the C header, and to what.
const SETTINGS: [(i32, i32); 5] = [
    (4002, 16_000), // bits a second
    (4010, 5),      // how hard it works, 0 to 10
    (4012, 1),      // each piece also carries the one before it, in less detail
    (4014, 10),     // percent lost that it reckons with, so that it does so
    (4024, 3001),   // speech, not music
];

pub struct Encoder(*mut OpusEncoder);

// SAFETY: it points to memory of its own, which only `&mut self` touches.
unsafe impl Send for Encoder {}

impl Encoder {
    pub fn new() -> Option<Self> {
        let mut error = 0;
        // SAFETY: a valid rate and count of channels, and room for the error.
        let new = unsafe { opus_encoder_create(RATE as i32, 1, FOR_SPEECH, &mut error) };
        if new.is_null() || error != 0 {
            return None;
        }
        for (what, to) in SETTINGS {
            // SAFETY: `new` is an encoder, and each of these takes one number.
            unsafe { opus_encoder_ctl!(new, what, to) };
        }
        Some(Self(new))
    }

    pub fn encode(&mut self, piece: &[f32; PIECE]) -> Option<Vec<u8>> {
        let mut out = vec![0; MOST_BYTES];
        // SAFETY: the piece has as many samples and `out` as many bytes as is said here.
        let long =
            unsafe { opus_encode_float(self.0, piece.as_ptr(), PIECE as i32, out.as_mut_ptr(), MOST_BYTES as i32) };
        out.truncate(usize::try_from(long).ok().filter(|n| *n > 0)?);
        Some(out)
    }
}

impl Drop for Encoder {
    fn drop(&mut self) {
        // SAFETY: made by `new`, and dropped once.
        unsafe { opus_encoder_destroy(self.0) }
    }
}

pub struct Decoder(*mut OpusDecoder);

// SAFETY: as for `Encoder`.
unsafe impl Send for Decoder {}

/// What is to be made into sound.
pub enum Piece<'a> {
    Came(&'a [u8]),
    /// Lost. This is the one after it, which has the rough shape of it.
    Before(&'a [u8]),
    /// Lost for good: a guess from what came before.
    Lost,
}

impl Decoder {
    pub fn new() -> Option<Self> {
        let mut error = 0;
        // SAFETY: as for the encoder.
        let new = unsafe { opus_decoder_create(RATE as i32, 1, &mut error) };
        (!new.is_null() && error == 0).then_some(Self(new))
    }

    /// `false`: that was no piece of a voice, and `out` is silent.
    pub fn decode(&mut self, piece: Piece, out: &mut [f32; PIECE]) -> bool {
        out.fill(0.0);
        let (bytes, before) = match piece {
            Piece::Came(bytes) => (Some(bytes), 0),
            Piece::Before(bytes) => (Some(bytes), 1),
            Piece::Lost => (None, 0),
        };
        // Another player sent this. Nothing longer than a piece may be is looked at.
        if bytes.is_some_and(|b| b.is_empty() || b.len() > MOST_BYTES) {
            return false;
        }
        let (at, long) = bytes.map_or((null(), 0), |b| (b.as_ptr(), b.len() as i32));
        // SAFETY: `at` has `long` bytes, or is null for a lost piece, and `out` has room for a piece.
        let made = unsafe { opus_decode_float(self.0, at, long, out.as_mut_ptr(), PIECE as i32, before) };
        let good = made == PIECE as i32 && out.iter().all(|x| x.is_finite());
        if good {
            // Whoever wants to hurt ears could make it any size.
            out.iter_mut().for_each(|x| *x = x.clamp(-1.0, 1.0));
        } else {
            out.fill(0.0);
        }
        good
    }
}

impl Drop for Decoder {
    fn drop(&mut self) {
        // SAFETY: made by `new`, and dropped once.
        unsafe { opus_decoder_destroy(self.0) }
    }
}
