//! Between the game's thread, which decides, and the sound card's, which must never wait.

use crate::book::Book;
use crate::lanes::{Lane, Playing, LANES};
use crate::mixer::{Bed, Head, Mixer, Room, Strike, Volumes, BEDS};
use crate::music::{Band, Mood};
use crate::Ear;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};

/// Strikes that wait for the sound card. When it stands still, no more are kept.
const KEPT: usize = 256;

#[derive(Default)]
struct Tray {
    strikes: Vec<Strike>,
    beds: Vec<Bed>,
    head: Head,
    room: Room,
    volumes: Volumes,
    /// The music's volume stands apart, 0 to 1.
    music: Option<(Mood, f32)>,
    /// Something new lies in it.
    fresh: bool,
}

#[derive(Default)]
struct Shared {
    tray: Mutex<Tray>,
    played: AtomicU64,
    voices: [Lane; LANES],
}

/// The side of the game.
pub struct Post(Arc<Shared>);

/// The side of the sound card.
pub struct Speaker {
    shared: Arc<Shared>,
    mixer: Mixer,
    strikes: Vec<Strike>,
    beds: Vec<Bed>,
    voices: Playing,
}

pub fn desk(book: Arc<Book>) -> (Post, Speaker) {
    let shared = Arc::new(Shared::default());
    let (strikes, beds) = (Vec::with_capacity(KEPT), Vec::with_capacity(BEDS * 2));
    (Post(Arc::clone(&shared)), Speaker { shared, mixer: Mixer::new(book), strikes, beds, voices: Playing::default() })
}

impl Post {
    /// Samples played so far, for [`Ear::look`].
    pub fn played(&self) -> u64 {
        self.0.played.load(Ordering::Acquire)
    }

    /// What the music goes by, and its volume. Until the first time it plays as in the wild.
    pub fn music(&self, mood: Mood, volume: f32) {
        self.0.tray.lock().unwrap_or_else(|broken| broken.into_inner()).music = Some((mood, volume));
    }

    /// The way of one voice to the sound card, 0 to `LANES` - 1.
    pub fn lane(&self, number: usize) -> &Lane {
        &self.0.voices[number]
    }

    /// Hands over what the ear has decided, and empties its strikes.
    pub fn hand_over(&self, ear: &mut Ear, head: Head, room: Room, volumes: Volumes) {
        // A panic on the other side can't leave anything half done in here that matters.
        let mut tray = self.0.tray.lock().unwrap_or_else(|broken| broken.into_inner());
        let room_left = KEPT.saturating_sub(tray.strikes.len());
        tray.strikes.extend(ear.strikes.drain(..).take(room_left));
        tray.beds.clear();
        tray.beds.extend_from_slice(&ear.beds[..ear.beds.len().min(BEDS * 2)]);
        (tray.head, tray.room, tray.volumes, tray.fresh) = (head, room, volumes, true);
    }
}

impl Speaker {
    /// Before it goes to the sound card. Without it there is no music.
    pub fn band(&mut self, band: Band) {
        self.mixer.band(band);
    }

    /// Fills left and right in turn. If the game is just handing something over, it comes a part later.
    pub fn fill(&mut self, out: &mut [f32]) {
        if let Ok(mut tray) = self.shared.tray.try_lock() {
            if std::mem::take(&mut tray.fresh) {
                // Swapped or copied into room that is there already, so nothing is allocated here.
                std::mem::swap(&mut self.strikes, &mut tray.strikes);
                self.beds.clear();
                self.beds.extend_from_slice(&tray.beds);
                self.mixer.head(tray.head);
                self.mixer.room(tray.room);
                self.mixer.volumes(tray.volumes);
                if let Some((mood, volume)) = tray.music {
                    self.mixer.mood(mood, volume);
                }
                drop(tray);
                self.strikes.drain(..).for_each(|s| self.mixer.strike(s));
                self.mixer.beds(&self.beds);
            }
        }
        self.mixer.fill(out);
        self.voices.add(&self.shared.voices, out);
        self.shared.played.store(self.mixer.played(), Ordering::Release);
    }

    pub fn sounding(&self) -> usize {
        self.mixer.sounding()
    }
}
