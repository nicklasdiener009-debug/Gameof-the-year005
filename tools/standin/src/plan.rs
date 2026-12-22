use crate::{body, Local, Shape};
use ff_api::{Box3, BuildKind, EntityId, PlayerCommand, PortRef, Refusal, Solids};
use ff_base::Pos;
use ff_content::{Amounts, Content, Flow, Port, PortKind, TransportKind};

fn size(content: &Content, kind: &BuildKind) -> Option<Pos> {
    Some(match kind {
        BuildKind::Machine { id } => content.machine(*id)?.size,
        BuildKind::Junction { id } | BuildKind::Vehicle { id } => content.transport(*id)?.size,
        BuildKind::Structure { id } => content.structure(*id)?.size,
    })
}

fn ports<'a>(content: &'a Content, kind: &BuildKind) -> &'a [Port] {
    match kind {
        BuildKind::Machine { id } => content.machine(*id).map_or(&[], |m| &m.ports),
        BuildKind::Junction { id } => content.transport(*id).map_or(&[], |t| &t.ports),
        BuildKind::Structure { .. } | BuildKind::Vehicle { .. } => &[],
    }
}

pub fn bounds(content: &Content, shape: &Shape) -> Box3 {
    match shape {
        Shape::Block { kind, pos, turn } => Box3::standing(*pos, size(content, kind).unwrap_or_default(), *turn),
        Shape::Line { points, .. } => {
            let mut b = Box3 { low: points[0], high: points[0] };
            for p in points {
                b.low = Pos::new(b.low.x.min(p.x), b.low.y.min(p.y), b.low.z.min(p.z));
                b.high = Pos::new(b.high.x.max(p.x), b.high.y.max(p.y), b.high.z.max(p.z));
            }
            b
        }
    }
}

fn length(points: &[Pos]) -> u64 {
    points.windows(2).map(|w| w[0].distance(w[1])).sum()
}

pub fn cost(content: &Content, shape: &Shape) -> Amounts {
    let none = Amounts::new();
    let (each, times) = match shape {
        Shape::Block { kind: BuildKind::Machine { id }, .. } => (content.machine(*id).map(|m| &m.build_cost), 1),
        Shape::Block { kind: BuildKind::Junction { id } | BuildKind::Vehicle { id }, .. } => {
            (content.transport(*id).map(|t| &t.build_cost), 1)
        }
        Shape::Block { kind: BuildKind::Structure { id }, .. } => (content.structure(*id).map(|s| &s.build_cost), 1),
        Shape::Line { kind, points, .. } => {
            let t = content.transport(*kind);
            let per = t.map_or(0, |t| t.cost_per_mm);
            (t.map(|t| &t.build_cost), if per == 0 { 1 } else { length(points).div_ceil(u64::from(per)) as u32 })
        }
    };
    each.unwrap_or(&none).iter().map(|(i, n)| (*i, n * times)).collect()
}

/// The solid boxes of something built. Stairs are a row of steps, up towards the north.
fn boxes(content: &Content, shape: &Shape, each: &mut dyn FnMut(&Box3)) {
    let Shape::Block { kind, pos, turn } = shape else { return };
    let BuildKind::Structure { id } = kind else { return each(&bounds(content, shape)) };
    let name = content.structure(*id).map_or("", |s| s.id.as_str());
    let all = size(content, kind).unwrap_or_default();
    if name.contains("door") {
        // An opening of 2 m by 3 m in the middle, for as long as doors don't open and close.
        let side = Pos::new((all.x - 2000) / 2, all.y, all.z);
        for x in [-1, 1] {
            let middle = Pos::new(x * (all.x - side.x) / 2, 0, 0);
            each(&Box3::standing(pos.plus(middle.quarter_turns(*turn)), side, *turn));
        }
        let top = Pos::new(2000, all.y - 3000, all.z);
        return each(&Box3::standing(pos.plus(Pos::new(0, 3000, 0)), top, *turn));
    }
    if !name.contains("stairs") {
        return each(&bounds(content, shape));
    }
    const STEPS: i32 = 20;
    for i in 0..STEPS {
        let middle = Pos::new(0, all.y * i / STEPS, all.z * (2 * i + 1) / (2 * STEPS) - all.z / 2);
        let step = Pos::new(all.x, all.y / STEPS, all.z / STEPS);
        each(&Box3::standing(pos.plus(middle.quarter_turns(*turn)), step, *turn));
    }
}

impl Solids for Local {
    fn solids(&self, area: &Box3, each: &mut dyn FnMut(&Box3)) {
        self.land.solids.iter().filter(|b| b.overlaps(area)).for_each(&mut *each);
        for shape in self.built.values() {
            if matches!(shape, Shape::Block { .. }) && bounds(&self.content, shape).overlaps(area) {
                boxes(&self.content, shape, &mut |b| {
                    if b.overlaps(area) {
                        each(b);
                    }
                });
            }
        }
    }
}

impl Local {
    pub(crate) fn ports_of(&self, entity: EntityId) -> &[Port] {
        match self.built.get(&entity) {
            Some(Shape::Block { kind, .. }) => ports(&self.content, kind),
            _ => &[],
        }
    }

    fn port(&self, port: PortRef) -> Result<Port, Refusal> {
        let Some(Shape::Block { kind, pos, turn }) = self.built.get(&port.entity) else {
            return Err(Refusal::NoSuchThing {});
        };
        let p = ports(&self.content, kind).get(usize::from(port.port)).ok_or(Refusal::WrongPort {})?;
        let taken =
            self.built.values().any(|s| matches!(s, Shape::Line { from, to, .. } if *from == port || *to == port));
        if taken {
            return Err(Refusal::PortTaken {});
        }
        Ok(Port { pos: pos.plus(p.pos.quarter_turns(*turn)), out: p.out.quarter_turns(*turn), ..*p })
    }

    pub(crate) fn plan(&self, command: &PlayerCommand) -> Result<(Shape, Amounts), Refusal> {
        let shape = match command {
            PlayerCommand::Place { kind, pos, turn } => {
                let size = size(&self.content, kind).ok_or(Refusal::NoSuchThing {})?;
                let shape = Shape::Block { kind: kind.clone(), pos: *pos, turn: turn.get() };
                let b = Box3::standing(*pos, size, turn.get());
                self.reach(&b)?;
                let mut hit = b.overlaps(&body::shape(self.body.pos));
                self.solids(&b, &mut |_| hit = true);
                if hit {
                    return Err(Refusal::Blocked {});
                }
                let (mut low, mut high) = (i32::MAX, i32::MIN);
                for i in 0..=4 {
                    for k in 0..=4 {
                        let x = b.low.x + (b.high.x - b.low.x) / 4 * i;
                        let h = self.land.height(x, b.low.z + (b.high.z - b.low.z) / 4 * k);
                        (low, high) = (low.min(h), high.max(h));
                    }
                }
                if high > b.low.y + 100 {
                    return Err(Refusal::Blocked {});
                }
                // It stands on the land, or touches something that is built.
                let mut touches = b.low.y - low <= 2000;
                let around = Box3 { low: b.low.plus(Pos::new(-1, -1, -1)), high: b.high.plus(Pos::new(1, 1, 1)) };
                self.solids(&around, &mut |_| touches = true);
                if !touches {
                    return Err(Refusal::NotPossibleHere {});
                }
                shape
            }
            PlayerCommand::PlaceLine { kind, from, to, via } => {
                let t = self.content.transport(*kind).ok_or(Refusal::NoSuchThing {})?;
                let want = match t.kind {
                    TransportKind::Belt | TransportKind::Lift => PortKind::Belt,
                    TransportKind::Pipe => PortKind::Pipe,
                    TransportKind::Shaft => PortKind::Shaft,
                    _ => return Err(Refusal::Invalid {}),
                };
                let (a, b) = (self.port(*from)?, self.port(*to)?);
                let flows = want == PortKind::Shaft || (a.flow, b.flow) == (Flow::Out, Flow::In);
                if a.kind != want || b.kind != want || !flows || from.entity == to.entity {
                    return Err(Refusal::WrongPort {});
                }
                let mut points = vec![a.pos];
                points.extend(via);
                points.push(b.pos);
                let shape = Shape::Line { kind: *kind, from: *from, to: *to, points: points.clone() };
                self.reach(&bounds(&self.content, &shape))?;
                if t.max_length_mm > 0 && length(&points) > u64::from(t.max_length_mm) {
                    return Err(Refusal::TooLong {});
                }
                for w in points.windows(2) {
                    let flat = Pos { y: w[0].y, ..w[1] }.distance(w[0]);
                    let rise = u64::from((w[1].y - w[0].y).unsigned_abs());
                    if t.max_slope_pct > 0 && rise * 100 > flat * u64::from(t.max_slope_pct) {
                        return Err(Refusal::TooSteep {});
                    }
                    self.free(w[0], w[1])?;
                }
                shape
            }
            _ => return Err(Refusal::Invalid {}),
        };
        let cost = cost(&self.content, &shape);
        Ok((shape, cost))
    }

    /// Nothing solid and no land in the way of a piece of line.
    fn free(&self, a: Pos, b: Pos) -> Result<(), Refusal> {
        let long = a.distance(b);
        let at = |i: i32, parts: i32| {
            let part = |p: i32, q: i32| p + ((i64::from(q) - i64::from(p)) * i64::from(i) / i64::from(parts)) as i32;
            Pos::new(part(a.x, b.x), part(a.y, b.y), part(a.z, b.z))
        };
        let parts = (long / 250).max(1) as i32;
        let mut hit = (0..=parts).map(|i| at(i, parts)).any(|p| self.land.height(p.x, p.z) > p.y);
        let around = Box3 {
            low: Pos::new(a.x.min(b.x), a.y.min(b.y), a.z.min(b.z)),
            high: Pos::new(a.x.max(b.x), a.y.max(b.y) + 300, a.z.max(b.z)),
        };
        // Ports lie in the side of their machine: only deeper than 4 cm counts. The thinnest
        // wall is 20 cm, so steps of 5 cm can't jump over one.
        let deep = |p: Pos, b: &Box3| {
            p.x > b.low.x + 40
                && p.x < b.high.x - 40
                && p.z > b.low.z + 40
                && p.z < b.high.z - 40
                && p.y + 300 > b.low.y
                && p.y < b.high.y
        };
        let fine = (long / 50).max(1) as i32;
        self.solids(&around, &mut |solid| hit |= (0..=fine).any(|i| deep(at(i, fine), solid)));
        if hit {
            Err(Refusal::Blocked {})
        } else {
            Ok(())
        }
    }
}
