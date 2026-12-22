use ff_api::{Box3, Ground, Solids};
use ff_base::{cos, sin, Pos, UNIT};

#[derive(Clone, Copy, Default, Debug)]
pub struct Input {
    pub right: i8,
    pub forward: i8,
    pub turn: u16,
    pub jump: bool,
    pub sprint: bool,
    pub seen: bool,
}

/// Speeds in mm/s.
const WALK: i32 = 5000;
const SPRINT: i32 = 8500;
const JUMP: i32 = 7300;
/// Each step the speed goes this part of the way to the wanted one, so walking starts and
/// ends softly, but at least and at most by the amounts next to it.
const GRIP: (i32, i32, i32) = (7, 90, 480);
const AIR: (i32, i32, i32) = (30, 30, 180);
/// Steps in which a jump still counts: pressed just before landing, or just after an edge.
const EARLY: u8 = 7;
const LATE: u8 = 6;
const FALL: i32 = 370;
const FASTEST_FALL: i32 = 40_000;
/// Walks up this without jumping, and stays on the ground going down it.
const STEP_UP: i32 = 450;
/// Rise per metre above which land is too steep to walk up.
const STEEP: i32 = 1000;

#[derive(Clone, Debug)]
pub struct Body {
    pub pos: Pos,
    pub speed: Pos,
    pub on_ground: bool,
    pub turn: u16,
    /// What is left of a millimetre, in sixtieths.
    rest: Pos,
    /// Steps left in which a wish to jump holds, and since leaving the ground by walking.
    wish: u8,
    edge: u8,
}

pub fn shape(pos: Pos) -> Box3 {
    Box3::standing(pos, Pos::new(600, 1800, 600), 0)
}

fn hits(solids: &dyn Solids, area: &Box3) -> bool {
    let mut hit = false;
    solids.solids(area, &mut |b| hit |= b.overlaps(area));
    hit
}

impl Body {
    pub fn at(pos: Pos) -> Self {
        Self { pos, speed: Pos::default(), on_ground: true, turn: 0, rest: Pos::default(), wish: 0, edge: 0 }
    }

    pub fn step(&mut self, input: &Input, ground: &dyn Ground, solids: &dyn Solids) {
        self.turn = input.turn;
        let (s, c) = (i64::from(sin(input.turn)), i64::from(cos(input.turn)));
        let (r, f) = (i64::from(input.right), i64::from(input.forward));
        let long = (ff_base::isqrt((r * r + f * f) as u128) as i64).max(127);
        let top = i64::from(if input.sprint && input.forward > 0 { SPRINT } else { WALK });
        let want = |v: i64| (v * top / long / i64::from(UNIT)) as i32;
        let (wx, wz) = (want(r * c + f * s), want(f * c - r * s));
        let (part_of, least, most) = if self.on_ground { GRIP } else { AIR };
        // Towards the wanted speed in a straight line, so turning never speeds up.
        let (dx, dz) = (wx - self.speed.x, wz - self.speed.z);
        let gap = ff_base::isqrt((i64::from(dx).pow(2) + i64::from(dz).pow(2)) as u128) as i64;
        let grip = (gap / i64::from(part_of)).clamp(i64::from(least), i64::from(most)) as i32;
        let part = |d: i32| if gap <= i64::from(grip) { d } else { (i64::from(d) * i64::from(grip) / gap) as i32 };
        if self.on_ground || r != 0 || f != 0 {
            self.speed.x += part(dx);
            self.speed.z += part(dz);
        }
        self.wish = if input.jump { EARLY } else { self.wish.saturating_sub(1) };
        self.edge = if self.on_ground { LATE } else { self.edge.saturating_sub(1) };
        if self.wish > 0 && self.edge > 0 && !self.on_a_cliff(ground) {
            (self.speed.y, self.rest.y) = (JUMP, 0);
            self.on_ground = false;
            (self.wish, self.edge) = (0, 0);
        }

        let take = |rest: &mut i32, speed: i32| {
            *rest += speed;
            let whole = rest.div_euclid(60);
            *rest = rest.rem_euclid(60);
            whole
        };
        let (mx, mz) = (take(&mut self.rest.x, self.speed.x), take(&mut self.rest.z, self.speed.z));
        if !self.slide(Pos::new(mx, 0, 0), ground, solids) {
            self.speed.x = 0;
        }
        if !self.slide(Pos::new(0, 0, mz), ground, solids) {
            self.speed.z = 0;
        }

        // Down, or up in a jump.
        if self.on_ground {
            let low = self.pos.y - STEP_UP;
            let floor = self.floor(low, ground, solids);
            if floor > low {
                self.pos.y = floor;
            } else {
                self.on_ground = false;
            }
        }
        if !self.on_ground {
            self.speed.y = (self.speed.y - FALL).max(-FASTEST_FALL);
            let my = take(&mut self.rest.y, self.speed.y);
            if my > 0 {
                let mut area = shape(self.pos);
                area.high.y += my;
                if hits(solids, &area) {
                    self.speed.y = 0;
                } else {
                    self.pos.y += my;
                }
            } else {
                let floor = self.floor(self.pos.y + my, ground, solids);
                self.on_ground = floor > self.pos.y + my || my == 0 && floor == self.pos.y;
                self.pos.y = if self.on_ground { floor } else { self.pos.y + my };
                if self.on_ground {
                    (self.speed.y, self.rest.y) = (0, 0);
                }
            }
        }
    }

    /// Stands on land that is too steep to walk up. From there nobody jumps any higher.
    fn on_a_cliff(&self, ground: &dyn Ground) -> bool {
        const FAR: i32 = 300;
        let Pos { x, y, z } = self.pos;
        let across = (ground.height(x + FAR, z) - ground.height(x - FAR, z)).abs();
        let along = (ground.height(x, z + FAR) - ground.height(x, z - FAR)).abs();
        ground.height(x, z) >= y && across.max(along) > 2 * FAR * STEEP / 1000
    }

    /// Goes as far as there is room. False when something stopped it.
    fn slide(&mut self, by: Pos, ground: &dyn Ground, solids: &dyn Solids) -> bool {
        let free = self.walk(by, ground, solids);
        let mut left = by;
        while !free && left != Pos::default() {
            left = Pos::new(left.x / 2, 0, left.z / 2);
            self.walk(left, ground, solids);
        }
        free
    }

    /// Goes there if there is room, over a small step if need be.
    fn walk(&mut self, by: Pos, ground: &dyn Ground, solids: &dyn Solids) -> bool {
        if by == Pos::default() {
            return true;
        }
        let mut to = self.pos.plus(by);
        if !ground.inside(to.x, to.z) {
            return false;
        }
        let land = ground.height(to.x, to.z);
        if land > to.y {
            let far = by.x.abs() + by.z.abs();
            if land - to.y > (far * STEEP / 1000).max(1) {
                return false;
            }
            to.y = land;
        }
        if hits(solids, &shape(to)) {
            if !self.on_ground {
                return false;
            }
            let up = Pos { y: to.y + STEP_UP, ..to };
            if hits(solids, &shape(up)) || hits(solids, &shape(Pos { y: up.y, ..self.pos })) {
                return false;
            }
            to = Pos { y: Self { pos: up, ..self.clone() }.floor(to.y, ground, solids), ..to };
        }
        self.pos = to;
        true
    }

    /// The highest thing to stand on between `low` and the feet.
    fn floor(&self, low: i32, ground: &dyn Ground, solids: &dyn Solids) -> i32 {
        let mut area = shape(self.pos);
        (area.low.y, area.high.y) = (low, self.pos.y);
        let mut top = low.max(ground.height(self.pos.x, self.pos.z));
        solids.solids(&area, &mut |b| {
            if b.high.y <= self.pos.y {
                top = top.max(b.high.y);
            }
        });
        top
    }
}
