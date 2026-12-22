use crate::route::{route, End, Route};
use crate::scene::{body_of, mm, real};
use crate::{Hit, Scene, Socket, Thing, What};
use ff_api::{Box3, BuildKind, EntityId, Ground, PlayerCommand, QuarterTurn};
use ff_base::Pos;
use ff_content::{Content, Flow, PortKind, TransportId, TransportKind};

/// Places snap to this grid, or to the fine one.
const GRID: i32 = 500;
const FINE: i32 = 100;
/// How far from the look a port still catches a line.
const CATCH: f64 = 1200.0;
/// A line without a port at hand runs this high above what is pointed at.
const LINE_HEIGHT: i32 = 1000;
/// How far away things can be pointed at.
pub const REACH: f64 = 30_000.0;

#[derive(Clone, PartialEq, Eq, Debug)]
pub enum Choice {
    Block(BuildKind),
    Line(TransportId),
    /// Taking things away.
    Remove,
}

#[derive(Clone, PartialEq, Debug)]
pub enum Ghost {
    Block {
        kind: BuildKind,
        pos: Pos,
        turn: u8,
        size: Pos,
    },
    Line {
        kind: TransportId,
        points: Vec<Pos>,
        from: Option<Socket>,
        to: Option<Socket>,
    },
    /// The thing that would go.
    Mark {
        entity: EntityId,
    },
}

/// What a click would do now.
#[derive(Clone, PartialEq, Debug)]
pub struct Proposal {
    pub ghost: Ghost,
    /// `None` when the click only adds a point to a line, or when it can't work.
    pub command: Option<PlayerCommand>,
    /// The line would run back over itself: a click does nothing.
    pub folded: bool,
}

/// Where the player looks.
#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Look {
    pub eye: [f64; 3],
    pub way: [f64; 3],
    /// `None` when there is only sky.
    pub hit: Option<Hit>,
}

/// How a building piece joins others.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum Form {
    Slab,
    Wall,
    Stairs,
    Other,
}

/// Read from the shape, because the loaded content does not keep the kind of a structure.
fn form(content: &Content, kind: &BuildKind) -> Option<Form> {
    let BuildKind::Structure { id } = kind else { return None };
    let s = content.structure(*id)?;
    Some(if s.id.contains("stairs") {
        Form::Stairs
    } else if s.size.y <= 500 && s.size.x.min(s.size.z) >= 1000 {
        Form::Slab
    } else if s.size.y.min(s.size.x.max(s.size.z)) >= 2 * s.size.x.min(s.size.z) {
        Form::Wall
    } else {
        Form::Other
    })
}

#[derive(Default)]
pub struct Tool {
    choice: Option<Choice>,
    turn: u8,
    lift_mm: i32,
    fine: bool,
    start: Option<Socket>,
    clicked: Vec<Pos>,
}

impl Tool {
    /// Takes something in hand, or nothing. The turn stays, so a row of machines is quick.
    pub fn choose(&mut self, choice: Option<Choice>) {
        self.choice = choice;
        self.lift_mm = 0;
        self.start = None;
        self.clicked.clear();
    }

    pub fn choice(&self) -> Option<&Choice> {
        self.choice.as_ref()
    }

    pub fn rotate(&mut self, quarters: i8) {
        self.turn = (i16::from(self.turn) + i16::from(quarters)).rem_euclid(4) as u8;
    }

    /// Higher or lower by whole grid steps, for building in the air or in rough land.
    pub fn lift(&mut self, steps: i32) {
        let step = if self.fine { FINE } else { GRID };
        self.lift_mm = (self.lift_mm + steps * step).clamp(-20_000, 20_000);
    }

    pub fn set_fine(&mut self, fine: bool) {
        self.fine = fine;
    }

    pub fn fine(&self) -> bool {
        self.fine
    }

    /// One step back: the last point, then the start, then the choice. False when empty.
    pub fn back(&mut self) -> bool {
        if self.clicked.pop().is_some() || self.start.take().is_some() {
            return true;
        }
        let had = self.choice.is_some();
        self.choose(None);
        had
    }

    /// Something was taken away: a line that started there starts anew.
    pub fn forget(&mut self, entity: EntityId) {
        if self.start.is_some_and(|s| s.port.entity == entity) {
            self.start = None;
            self.clicked.clear();
        }
    }

    /// What the tool shows for this look.
    pub fn propose(&self, content: &Content, ground: &dyn Ground, scene: &Scene, look: &Look) -> Option<Proposal> {
        match self.choice.as_ref()? {
            Choice::Remove => {
                let entity = look.hit?.entity?;
                let command = Some(PlayerCommand::Remove { entity });
                Some(Proposal { ghost: Ghost::Mark { entity }, command, folded: false })
            }
            Choice::Block(kind) => self.block(content, ground, scene, look, kind),
            Choice::Line(kind) => self.line(content, scene, look, *kind),
        }
    }

    /// Carries out a click. Gives the wish to send, if there is one.
    pub fn click(&mut self, proposal: &Proposal) -> Option<PlayerCommand> {
        if proposal.folded {
            return None;
        }
        if let Ghost::Line { from, points, .. } = &proposal.ghost {
            if proposal.command.is_some() {
                self.start = None;
                self.clicked.clear();
            } else if self.start.is_none() {
                self.start = *from;
            } else if let Some(p) = points.last() {
                if self.clicked.last() != Some(p) {
                    self.clicked.push(*p);
                }
            }
        }
        proposal.command.clone()
    }

    fn snap(&self, v: f64) -> i32 {
        let grid = if self.fine { FINE } else { GRID };
        (v / f64::from(grid)).round() as i32 * grid
    }

    /// The middle of something `size` wide, so that its sides lie on the grid.
    fn snap_middle(&self, v: f64, size: i32) -> i32 {
        let half = size / 2;
        self.snap(v - f64::from(half)) + half
    }

    fn block(
        &self,
        content: &Content,
        ground: &dyn Ground,
        scene: &Scene,
        look: &Look,
        kind: &BuildKind,
    ) -> Option<Proposal> {
        let (size, _) = body_of(content, kind)?;
        let (wide, deep) = if self.turn.is_multiple_of(2) { (size.x, size.z) } else { (size.z, size.x) };
        let mut hit = look.hit?;
        if hit.entity.and_then(|e| scene.get(e)).is_some_and(|t| matches!(t.what, What::Line { .. })) {
            // Nothing stands on a belt: what lies behind it counts.
            hit = scene.aim_at(ground, look.eye, look.way, REACH, false)?;
        }
        let target = hit.entity.and_then(|e| scene.get(e));
        let mut at = hit.point;
        // The place along x and z when a neighbour decides it, not the grid.
        let mut exact = [None; 2];
        let mut floor = None;
        if let Some(thing) = target {
            let (low, high) = (thing.bounds.low, thing.bounds.high);
            let same = matches!((&thing.what, kind),
                (What::Block { kind: a, .. }, b) if a == b && matches!(b, BuildKind::Structure { .. }));
            if hit.side.y > 0 {
                // On top of it.
                floor = Some(high.y);
            } else if hit.side.y < 0 {
                floor = Some(low.y - size.y);
            } else {
                // Beside it, at the same height: rows of walls and floors join up.
                at[0] += f64::from(hit.side.x * wide / 2);
                at[2] += f64::from(hit.side.z * deep / 2);
                floor = Some(low.y);
            }
            if same {
                // The next piece lines up with this one, not with the grid.
                let middle = |a: i32, b: i32| a + (b - a) / 2;
                let (x, z) = (middle(low.x, high.x), middle(low.z, high.z));
                let face =
                    |side: i32, low: i32, high: i32, wide: i32| if side > 0 { high + wide / 2 } else { low - wide / 2 };
                if hit.side.x != 0 {
                    exact = [Some(face(hit.side.x, low.x, high.x, wide)), Some(z)];
                } else if hit.side.z != 0 {
                    exact = [Some(x), Some(face(hit.side.z, low.z, high.z, deep))];
                } else if (high.x - low.x, high.z - low.z) == (wide, deep) {
                    exact = [Some(x), Some(z)];
                }
            }
        }
        if let Some(place) = self.joined(content, look, &hit, target, kind, size) {
            let pos = place.plus(Pos::new(0, self.lift_mm, 0));
            return Some(self.placed(kind, pos, size));
        }
        let x = exact[0].unwrap_or_else(|| self.snap_middle(at[0], wide));
        let z = exact[1].unwrap_or_else(|| self.snap_middle(at[2], deep));
        let floor = floor.unwrap_or_else(|| {
            // Rough land: stand on its highest point below, on a full step, so that
            // neighbours end up level.
            let step = if self.fine { FINE } else { GRID };
            let mut top = i32::MIN;
            for i in 0..=4 {
                for k in 0..=4 {
                    top = top.max(ground.height(x - wide / 2 + wide / 4 * i, z - deep / 2 + deep / 4 * k));
                }
            }
            top.div_euclid(step) * step + if top.rem_euclid(step) > step / 10 { step } else { 0 }
        });
        let pos = Pos::new(x, floor + self.lift_mm, z);
        Some(self.placed(kind, pos, size))
    }

    fn placed(&self, kind: &BuildKind, pos: Pos, size: Pos) -> Proposal {
        Proposal {
            ghost: Ghost::Block { kind: kind.clone(), pos, turn: self.turn, size },
            command: Some(PlayerCommand::Place { kind: kind.clone(), pos, turn: QuarterTurn::new(self.turn) }),
            folded: false,
        }
    }

    /// Floors join what carries them: the top of stairs, the top of a wall, or the edge of
    /// another floor that is closest to the look. So a storey needs no counting of heights.
    fn joined(
        &self,
        content: &Content,
        look: &Look,
        hit: &Hit,
        target: Option<&Thing>,
        kind: &BuildKind,
        size: Pos,
    ) -> Option<Pos> {
        let Some(Thing { what: What::Block { kind: other, pos, turn }, bounds, .. }) = target else { return None };
        if form(content, kind)? != Form::Slab {
            return None;
        }
        let (wide, deep) = if self.turn.is_multiple_of(2) { (size.x, size.z) } else { (size.z, size.x) };
        let (side, point) = (hit.side, mm(hit.point));
        let (low, high) = (bounds.low, bounds.high);
        match form(content, other)? {
            Form::Stairs => {
                let (theirs, _) = body_of(content, other)?;
                let up = Pos::new(0, 0, 1).quarter_turns(*turn);
                let far = theirs.z / 2 + if up.x == 0 { deep } else { wide } / 2;
                Some(pos.plus(Pos::new(up.x * far, theirs.y, up.z * far)))
            }
            // It rests on the wall and reaches to the side the player looks from.
            Form::Wall if side.y > 0 || point.y > low.y + (high.y - low.y) / 2 => {
                let middle = Pos::new(low.x + (high.x - low.x) / 2, high.y, low.z + (high.z - low.z) / 2);
                let toward = |from: f64, to: i32| if from < f64::from(to) { -1 } else { 1 };
                Some(if high.x - low.x < high.z - low.z {
                    let s = toward(look.eye[0], middle.x);
                    Pos { x: middle.x - s * (high.x - low.x) / 2 + s * wide / 2, ..middle }
                } else {
                    let s = toward(look.eye[2], middle.z);
                    Pos { z: middle.z - s * (high.z - low.z) / 2 + s * deep / 2, ..middle }
                })
            }
            Form::Slab if side.y != 0 => {
                let (x, z) = (point.x - pos.x, point.z - pos.z);
                let (half_x, half_z) = ((high.x - low.x) / 2, (high.z - low.z) / 2);
                let along_x = i64::from(x.abs()) * i64::from(half_z) > i64::from(z.abs()) * i64::from(half_x);
                Some(if along_x {
                    pos.plus(Pos::new(x.signum() * (half_x + wide / 2), 0, 0))
                } else {
                    pos.plus(Pos::new(0, 0, if z < 0 { -1 } else { 1 } * (half_z + deep / 2)))
                })
            }
            _ => None,
        }
    }

    fn line(&self, content: &Content, scene: &Scene, look: &Look, kind: TransportId) -> Option<Proposal> {
        let transport = content.transport(kind)?;
        let port = match transport.kind {
            TransportKind::Belt | TransportKind::Lift => PortKind::Belt,
            TransportKind::Pipe => PortKind::Pipe,
            TransportKind::Shaft => PortKind::Shaft,
            _ => return None,
        };
        let caught = self.catch(scene, look, port);
        let Some(start) = self.start else {
            let points = caught.map(|s| s.pos).into_iter().collect();
            let ghost = Ghost::Line { kind, points, from: caught, to: None };
            return Some(Proposal { ghost, command: None, folded: false });
        };
        let end = match caught {
            Some(s) => End { pos: s.pos, out: Some(s.out) },
            None => {
                let p = mm(look.hit?.point);
                let y = self.snap(f64::from(p.y + LINE_HEIGHT + self.lift_mm));
                // Openings may lie off the grid: straight on from the last point stays straight.
                let last = self.clicked.last().copied().unwrap_or(start.pos);
                let near = |v: i32, old: i32| {
                    let snapped = self.snap(f64::from(v));
                    if (snapped - old).abs() < GRID {
                        old
                    } else {
                        snapped
                    }
                };
                End { pos: Pos::new(near(p.x, last.x), y, near(p.z, last.z)), out: None }
            }
        };
        let from = End { pos: start.pos, out: Some(start.out) };
        let lift = transport.kind == TransportKind::Lift;
        let Route { points, clean } = route(scene, from, &self.clicked, end, lift);
        let command = caught.filter(|_| clean && points.len() > 1).map(|to| {
            // Goods run from an exit to an entrance, whichever was clicked first.
            let mut via: Vec<Pos> = points[1..points.len() - 1].to_vec();
            let (mut a, mut b) = (start.port, to.port);
            if start.flow == Flow::In && port != PortKind::Shaft {
                std::mem::swap(&mut a, &mut b);
                via.reverse();
            }
            PlayerCommand::PlaceLine { kind, from: a, to: b, via }
        });
        Some(Proposal { ghost: Ghost::Line { kind, points, from: Some(start), to: caught }, command, folded: !clean })
    }

    /// The free port the player means: of the machine they look at, or close to the look.
    fn catch(&self, scene: &Scene, look: &Look, kind: PortKind) -> Option<Socket> {
        let (seen, entity) = look.hit.map_or((REACH, None), |h| (h.distance, h.entity));
        let end: [f64; 3] = std::array::from_fn(|i| look.eye[i] + look.way[i] * (seen + 1500.0));
        let r = 3.0 * CATCH;
        let area = Box3 {
            low: mm(std::array::from_fn(|i| look.eye[i].min(end[i]) - r)),
            high: mm(std::array::from_fn(|i| look.eye[i].max(end[i]) + r)),
        };
        let score = |s: &Socket| {
            let d: [f64; 3] = std::array::from_fn(|i| real(s.pos)[i] - look.eye[i]);
            let far = (0..3).map(|i| d[i] * look.way[i]).sum::<f64>();
            let off = (0..3).map(|i| (d[i] - look.way[i] * far).powi(2)).sum::<f64>().sqrt();
            // The machine in view offers its ports from further away than the ones behind it.
            let mine = entity == Some(s.port.entity);
            let hidden = far > seen + 1500.0 && !mine;
            (far > 0.0 && !hidden && off < if mine { 3.0 * CATCH } else { CATCH }).then_some({
                // Of two in one line the one that faces the player, then the nearer one.
                let away = (0..3).map(|i| real(s.out)[i] * look.way[i]).sum::<f64>() > 0.0;
                off + far * 0.05 + if away { CATCH } else { 0.0 }
            })
        };
        scene
            .sockets(&area, kind)
            .into_iter()
            .filter(|s| match &self.start {
                None => true,
                Some(a) => a.port.entity != s.port.entity && (kind == PortKind::Shaft || a.flow != s.flow),
            })
            .filter_map(|s| score(&s).map(|d| (d, s)))
            .min_by(|a, b| a.0.total_cmp(&b.0))
            .map(|(_, s)| s)
    }
}
