//! Fights, as C sees them.

use crate::c::{metres, FfPoint};
use crate::layout::c_structs;
use crate::{Client, SwordDoing};
use ff_api::Event;
use ff_protocol::PARTS;
use std::ptr::null;

c_structs! {
    LAYOUT

    #[derive(Clone, Copy)]
    pub struct FfSword {
        pub player: u32,
        pub team: u32,
        pub feet: FfPoint,
        pub turn: f32,
        pub yaw: f32,
        pub pitch: f32,
        pub reach: f32,
        pub lift: f32,
        pub doing: u32,
        pub stab: u32,
        pub spent: u32,
        pub since: f32,
        pub length: f32,
        pub side: f32,
        pub own: u32,
        /// 0 longsword, 1 axe, 2 mace, 3 dagger, 4 fists, 5 bow, 6 sword and shield.
        pub weapon: u32,
        /// Head, body, limbs: 0 work clothes, 1 padded, 2 riveted, 3 plate.
        pub armour: [u32; 3],
    }

    #[derive(Clone, Copy)]
    pub struct FfBlow {
        pub what: u32,
        pub by: u32,
        pub who: u32,
        pub part: i32,
        pub damage: f32,
        pub reserved: u32,
        pub at: FfPoint,
    }

    #[derive(Clone, Copy)]
    pub struct FfArrow {
        pub by: u32,
        pub reserved: u32,
        pub at: FfPoint,
        /// Where it flies, in metres a second.
        pub way: FfPoint,
    }

    pub struct FfFights {
        pub size: u32,
        pub armed: u32,
        pub swords: *const FfSword,
        pub sword_count: usize,
        pub blows: *const FfBlow,
        pub blow_count: usize,
        pub life: u32,
        pub parts: [u32; 7],
        pub lies: u32,
        pub gets_up_in: f32,
        pub arrows: *const FfArrow,
        pub arrow_count: usize,
    }
}

const _: () = assert!(PARTS == 7);

/// An arrow since it left the bow. The client flies it by itself until the server says where it stopped.
struct Flying {
    by: u32,
    at: ff_base::Pos,
    speed: ff_base::Pos,
    seconds: f64,
}

/// Longer than this no arrow is in the air.
const LONGEST_S: f64 = 3.2;

/// What the frame says about fights.
pub struct Swords {
    swords: Vec<FfSword>,
    blows: Vec<FfBlow>,
    flying: Vec<Flying>,
    arrows: Vec<FfArrow>,
    pub face: Box<FfFights>,
}

impl Default for Swords {
    fn default() -> Self {
        let face = FfFights {
            size: size_of::<FfFights>() as u32,
            armed: 0,
            swords: null(),
            sword_count: 0,
            blows: null(),
            blow_count: 0,
            life: 100,
            parts: [100; 7],
            lies: 0,
            gets_up_in: 0.0,
            arrows: null(),
            arrow_count: 0,
        };
        Self { swords: vec![], blows: vec![], flying: vec![], arrows: vec![], face: Box::new(face) }
    }
}

fn sword(s: &crate::Sword, me: Option<ff_api::PlayerId>) -> FfSword {
    let (doing, stab, spent, length) = match s.doing {
        SwordDoing::Nothing {} => (0, false, false, 0),
        SwordDoing::WindsUp { stab, steps } => (1, stab, false, steps),
        SwordDoing::Strikes { stab, spent } => (2, stab, spent, 0),
        SwordDoing::Recovers {} => (3, false, false, 0),
        SwordDoing::Reels {} => (4, false, false, 0),
        SwordDoing::Guards {} => (5, false, false, 0),
        SwordDoing::StepsAside {} => (6, false, false, 0),
        SwordDoing::Lies {} => (7, false, false, 0),
    };
    let seconds = |steps: f64| (steps / ff_base::STEPS_PER_SECOND as f64) as f32;
    FfSword {
        player: s.player.0,
        team: s.team.0.into(),
        feet: metres(s.feet),
        turn: s.turn as f32,
        yaw: s.yaw as f32,
        pitch: s.pitch as f32,
        reach: (s.reach / 1000.0) as f32,
        lift: (s.lift / 1000.0) as f32,
        doing,
        stab: stab.into(),
        spent: spent.into(),
        since: seconds(s.since),
        length: seconds(length.into()),
        side: s.side.into(),
        own: (Some(s.player) == me).into(),
        weapon: s.gear[0].into(),
        armour: [s.gear[1], s.gear[2], s.gear[3]].map(u32::from),
    }
}

impl Swords {
    /// Before the notes of an update.
    pub fn clear(&mut self) {
        self.blows.clear();
    }

    /// Time goes on for the arrows.
    pub fn pass(&mut self, microseconds: u64) {
        let seconds = microseconds as f64 / 1e6;
        self.flying.iter_mut().for_each(|a| a.seconds += seconds);
        self.flying.retain(|a| a.seconds < LONGEST_S);
    }

    /// True if this belongs to a fight.
    pub fn note(&mut self, event: &Event) -> bool {
        let (what, by, who, part, damage, pos) = match *event {
            Event::Loosed { by, pos, speed } => {
                self.flying.push(Flying { by: by.0, at: pos, speed, seconds: 0.0 });
                return true;
            }
            Event::ArrowStopped { by, .. } => {
                if let Some(i) = self.flying.iter().position(|a| a.by == by.0) {
                    self.flying.remove(i);
                }
                return true;
            }
            Event::Struck { by, who, part, damage, pos } => (1, by.0, who.0, part.into(), damage, pos),
            Event::Blocked { by, who, parry, pos } => (2 + u32::from(parry), by.0, who.0, -1, 0, pos),
            Event::Clashed { by, pos } => (4, by.0, 0, -1, 0, pos),
            Event::Fell { who, by } => (5, by.0, who.0, -1, 0, <_>::default()),
            Event::GotUp { who } => (6, 0, who.0, -1, 0, <_>::default()),
            Event::NewBreath { who, life } => (7, 0, who.0, -1, life, <_>::default()),
            _ => return false,
        };
        let at = metres([pos.x.into(), pos.y.into(), pos.z.into()]);
        self.blows.push(FfBlow { what, by, who, part, damage: damage as f32 / 100.0, reserved: 0, at });
        true
    }

    pub fn fill(&mut self, client: &Client) {
        let me = client.view.player;
        self.swords = client.swords().iter().map(|s| sword(s, me)).collect();
        let (health, f) = (client.health(), &mut self.face);
        f.armed = self.swords.iter().any(|s| s.own != 0).into();
        (f.swords, f.sword_count) = (self.swords.as_ptr(), self.swords.len());
        (f.blows, f.blow_count) = (self.blows.as_ptr(), self.blows.len());
        (f.life, f.parts) = (health.life.into(), health.parts.map(u32::from));
        f.lies = health.lies_until.is_some().into();
        f.gets_up_in = client.gets_up_in() as f32;
        let drop = f64::from(client.arrow_drop_mm_s2());
        let arrow = |a: &Flying| {
            let (t, fall) = (a.seconds, drop * a.seconds);
            let on = |at: i32, speed: i32, sink: f64| f64::from(at) + (f64::from(speed) - sink) * t;
            let at = [on(a.at.x, a.speed.x, 0.0), on(a.at.y, a.speed.y, fall / 2.0), on(a.at.z, a.speed.z, 0.0)];
            let way = [f64::from(a.speed.x), f64::from(a.speed.y) - fall, f64::from(a.speed.z)];
            FfArrow { by: a.by, reserved: 0, at: metres(at), way: metres(way) }
        };
        self.arrows = self.flying.iter().map(arrow).collect();
        (f.arrows, f.arrow_count) = (self.arrows.as_ptr(), self.arrows.len());
    }
}
