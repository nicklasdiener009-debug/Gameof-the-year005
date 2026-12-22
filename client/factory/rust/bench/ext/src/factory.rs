//! Lays the test factory out in space: rows of machines, belts stacked in the aisles between them,
//! lifts up to those belts, and pipes and shafts.

use ff_factory_view::layout::*;
use godot::builtin::{Color, Vector3};
use serde::Deserialize;
use std::collections::BTreeMap;
use std::f32::consts::FRAC_PI_2;

#[derive(Deserialize)]
pub struct Input {
    kinds: BTreeMap<String, InputKind>,
    /// (goods per minute, metres per second), slowest first.
    belts: Vec<(f32, f32)>,
    gap_m: f32,
    items: BTreeMap<String, InputItem>,
    cells: Vec<InputCell>,
    machines: Vec<(String, i64, i64)>,
    lines: Vec<InputLine>,
}

#[derive(Deserialize)]
struct InputKind {
    size_cm: [f32; 3],
    roof: String,
    chimneys: u8,
    ports: BTreeMap<String, [f32; 3]>,
}

#[derive(Deserialize)]
struct InputItem {
    shape: u8,
    colour: [f32; 3],
}

#[derive(Deserialize)]
struct InputCell {
    site: usize,
    machines: (usize, usize),
}

#[derive(Deserialize)]
struct InputLine {
    item: String,
    pipe: bool,
    from: Vec<(End, Option<String>)>,
    to: Vec<(End, Option<String>)>,
    per_min: f32,
}

#[derive(Deserialize)]
#[serde(untagged)]
enum End {
    Machine(usize),
    #[allow(dead_code)]
    Delivery(String),
}

/// What the stand-in for the simulation needs to know.
pub struct Factory {
    pub layout: Layout,
    /// Goods per metre on each belt while it runs.
    pub density: Vec<f32>,
    pub gap: f32,
    /// Belts that stand still while the machine at their end is blocked.
    pub belts_of_machine: Vec<Vec<u32>>,
    pub middle: Vector3,
    /// Where the most belts are close together.
    pub busiest: Vector3,
}

/// How machines are spread over the land.
#[derive(Clone, Copy, PartialEq)]
pub enum Spread {
    /// One site of the test world.
    OneSite,
    /// Every site of the test world pushed together, far worse than the game plans for.
    AllInOnePlace,
    /// No machines: a hall full of belts, six floors of a hundred, all close by.
    OnlyBelts,
}

const AISLE: f32 = 4.0;
const LANES: [f32; 2] = [1.2, 2.8];
const FIRST_LEVEL: f32 = 4.0;
const LEVEL: f32 = 1.4;
const LONGEST: f32 = 50.0;

/// Where a line meets a machine or another part of itself; `flow` above 0 adds goods.
struct Stop {
    at: f32,
    flow: f32,
}

/// Gives overlapping stretches their own lane.
#[derive(Default)]
struct Lanes(Vec<Vec<(f32, f32)>>);

impl Lanes {
    fn take(&mut self, from: f32, to: f32) -> usize {
        let free = |l: &Vec<(f32, f32)>| l.iter().all(|&(a, b)| to + 1.0 < a || from - 1.0 > b);
        let lane = self.0.iter().position(free).unwrap_or_else(|| {
            self.0.push(vec![]);
            self.0.len() - 1
        });
        self.0[lane].push((from, to));
        lane
    }
}

pub fn lay_out(input: &Input, spread: Spread) -> Factory {
    let names: Vec<&String> = input.kinds.keys().collect();
    let kind_number: BTreeMap<&str, u16> = names.iter().enumerate().map(|(i, n)| (n.as_str(), i as u16)).collect();
    let good_number: BTreeMap<&str, u16> =
        input.items.keys().enumerate().map(|(i, n)| (n.as_str(), i as u16)).collect();
    let layout = Layout {
        kinds: input
            .kinds
            .iter()
            .map(|(id, k)| Kind {
                id: id.clone(),
                size: Vector3::from_array(k.size_cm) / 100.0,
                roof: match k.roof.as_str() {
                    "straw" => Roof::Straw,
                    "slate" => Roof::Slate,
                    "green" => Roof::Green,
                    _ => Roof::Tile,
                },
                chimneys: k.chimneys,
                turns: 0.5,
            })
            .collect(),
        goods: input
            .items
            .values()
            .map(|i| Good { shape: i.shape, colour: Color::from_rgb(i.colour[0], i.colour[1], i.colour[2]) })
            .collect(),
        ..Default::default()
    };
    let mut f = Factory {
        layout,
        density: vec![],
        gap: input.gap_m,
        belts_of_machine: vec![],
        middle: Vector3::ZERO,
        busiest: Vector3::ZERO,
    };

    if spread == Spread::OnlyBelts {
        for i in 0..600 * 3 {
            let (lane, piece) = (i / 3, i % 3);
            let at = Vector3::new((lane % 100) as f32 * 1.6, 1.0 + (lane / 100) as f32 * 2.5, piece as f32 * 40.0);
            let good = (lane % input.items.len()) as u16;
            let (_, speed) = input.belts[lane % input.belts.len()];
            f.layout.add_belt(&[at, at + Vector3::new(0.0, 0.0, 40.0)], speed, good);
            f.density.push(1.0 / input.gap_m);
        }
        f.middle = Vector3::new(80.0, 0.0, 60.0);
        f.busiest = f.middle;
        return f;
    }

    // Blocks of machines side by side, in lines of about the same length as depth.
    let boxes: Vec<(usize, [f32; 4])> = input
        .cells
        .iter()
        .enumerate()
        .filter(|(_, c)| spread == Spread::AllInOnePlace || c.site == 0)
        .map(|(i, c)| {
            let mut b = [f32::MAX, f32::MAX, f32::MIN, f32::MIN];
            for m in &input.machines[c.machines.0..c.machines.1] {
                let (x, z, s) = (m.1 as f32 / 100.0, m.2 as f32 / 100.0, input.kinds[&m.0].size_cm);
                b = [
                    b[0].min(x - s[0] / 200.),
                    b[1].min(z - s[2] / 200.),
                    b[2].max(x + s[0] / 200.),
                    b[3].max(z + s[2] / 200.),
                ];
            }
            (i, b)
        })
        .collect();
    let area: f32 = boxes.iter().map(|(_, b)| (b[2] - b[0] + 30.0) * (b[3] - b[1] + 15.0)).sum();
    let columns = (area.sqrt() / 230.0).ceil().max(1.0) as usize;
    let mut depth = vec![0.0f32; columns];
    let mut lines_of_cell: BTreeMap<usize, Vec<&InputLine>> = BTreeMap::new();
    for l in &input.lines {
        if let Some((End::Machine(m), _)) = l.from.first() {
            let cell = input.cells.partition_point(|c| c.machines.1 <= *m);
            lines_of_cell.entry(cell).or_default().push(l);
        }
    }
    for (cell, b) in &boxes {
        let column = (0..columns).min_by(|&a, &b| depth[a].total_cmp(&depth[b])).unwrap_or(0);
        let origin = (column as f32 * 230.0 + 30.0 - b[0], depth[column] + 8.0 - b[1]);
        depth[column] += b[3] - b[1] + 15.0;
        add_cell(&mut f, input, *cell, lines_of_cell.get(cell).map_or(&[], |l| l), origin, &kind_number, &good_number);
    }
    f.middle = Vector3::new(columns as f32 * 115.0, 0.0, depth.iter().copied().fold(0.0, f32::max) / 2.0);
    f.busiest = free_spot(&f.layout, busiest(&f.layout));
    f
}

/// Counts belt length in squares of 48 m, about what one looks at from inside.
fn busiest(layout: &Layout) -> Vector3 {
    let mut squares: BTreeMap<(i32, i32), (f32, Vector3)> = BTreeMap::new();
    for b in 0..layout.belts.len() as u32 {
        for p in layout.path(b).windows(2) {
            let middle = (p[0] + p[1]) / 2.0;
            let square = squares.entry(((middle.x / 48.0) as i32, (middle.z / 48.0) as i32)).or_default();
            let length = (p[1] - p[0]).length();
            *square = (square.0 + length, square.1 + middle * length);
        }
    }
    squares.values().max_by(|a, b| a.0.total_cmp(&b.0)).map_or(Vector3::ZERO, |s| s.1 / s.0)
}

/// Somewhere close to `near` where a player could stand or climb without being inside anything.
fn free_spot(layout: &Layout, near: Vector3) -> Vector3 {
    let to_line = |p: Vector3, a: Vector3, b: Vector3| {
        let along = b - a;
        let part = ((p - a).dot(along) / along.length_squared().max(1e-6)).clamp(0.0, 1.0);
        (a + along * part - p).length()
    };
    let close = |p: Vector3| (p - near).length() < 60.0;
    let belts = (0..layout.belts.len() as u32).flat_map(|b| layout.path(b).windows(2).map(|p| (p[0], p[1])));
    let lines: Vec<_> =
        belts.chain(layout.rods.iter().map(|r| (r.from, r.to))).filter(|l| close((l.0 + l.1) / 2.0)).collect();
    let machines: Vec<_> = layout.machines.iter().filter(|m| close(m.at)).collect();
    let room = |p: Vector3| {
        let machine = |m: &&Machine| {
            let half = layout.kinds[m.kind as usize].size / 2.0;
            let d = p - m.at - Vector3::UP * half.y;
            Vector3::new((d.x.abs() - half.x).max(0.0), (d.y.abs() - half.y).max(0.0), (d.z.abs() - half.z).max(0.0))
                .length()
        };
        let lines = lines.iter().map(|l| to_line(p, l.0, l.1));
        lines.chain(machines.iter().map(machine)).fold(3.0f32, f32::min)
    };
    let mut best = (f32::MIN, near);
    for i in 0..41 * 41 * 5 {
        let step = |n: usize| (n % 41) as f32 - 20.0;
        let p = Vector3::new(near.x + step(i), 1.7 + (i / 1681) as f32 * 2.5, near.z + step(i / 41));
        let value = room(p) - (p - near).length() * 0.03;
        if value > best.0 {
            best = (value, p);
        }
    }
    best.1
}

struct Row {
    z: f32,
    end: f32,
}

fn add_cell(
    f: &mut Factory,
    input: &Input,
    cell: usize,
    lines: &[&InputLine],
    origin: (f32, f32),
    kinds: &BTreeMap<&str, u16>,
    goods: &BTreeMap<&str, u16>,
) {
    let (from, to) = input.cells[cell].machines;
    let first = f.layout.machines.len();
    let mut rows: Vec<Row> = vec![];
    let mut row_of = vec![];
    let mut last: Option<(f32, f32)> = None;
    for (kind, x, z) in &input.machines[from..to] {
        let size = f.layout.kinds[kinds[kind.as_str()] as usize].size;
        let at = Vector3::new(*x as f32 / 100.0 + origin.0, 0.0, *z as f32 / 100.0 + origin.1);
        let (top, end) = (at.z - size.z / 2.0, at.z + size.z / 2.0);
        if rows.last().is_none_or(|r| (r.z - top).abs() > 0.1) {
            rows.push(Row { z: top, end });
            last = None;
        }
        let row = rows.len() - 1;
        rows[row].end = rows[row].end.max(end);
        // The drive shaft runs along the row, from machine to machine.
        if let Some((edge, middle)) = last {
            let y = 1.5;
            f.layout.rods.push(Rod {
                kind: RodKind::Shaft,
                from: Vector3::new(edge, y, middle),
                to: Vector3::new(at.x - size.x / 2.0, y, middle),
            });
        }
        last = Some((at.x + size.x / 2.0, at.z.min(top + 2.5)));
        row_of.push(row);
        f.layout.machines.push(Machine { kind: kinds[kind.as_str()], at, turn: std::f32::consts::PI });
        f.belts_of_machine.push(vec![]);
    }
    let left = f.layout.machines[first..].iter().map(|m| m.at.x).fold(f32::MAX, f32::min) - 6.0;
    let aisle = |a: usize| if a < rows.len() { rows[a].z - AISLE } else { rows[rows.len() - 1].end };
    let mut lanes: BTreeMap<usize, Lanes> = BTreeMap::new();
    let mut trunks = Lanes::default();
    for l in lines {
        // aisle -> stops along x, with the machine and its port
        let mut stops: BTreeMap<usize, Vec<(Stop, usize, Vector3)>> = BTreeMap::new();
        let mut delivered = 0.0;
        for (ends, sign) in [(&l.from, 1.0), (&l.to, -1.0)] {
            let share = sign * l.per_min / ends.len() as f32;
            for (end, port) in ends {
                let (End::Machine(m), Some(port)) = (end, port) else {
                    delivered += share;
                    continue;
                };
                let i = m - from;
                let p = Vector3::from_array(input.kinds[&input.machines[*m].0].ports[port]) / 100.0;
                let at = f.layout.machines[first + i].at + p;
                let a = row_of[i] + usize::from(p.z > 0.0);
                stops.entry(a).or_default().push((Stop { at: at.x, flow: share }, first + i, at));
            }
        }
        let good = goods[l.item.as_str()];
        let several = stops.len() > 1 || delivered != 0.0;
        let trunk = several.then(|| {
            let (a, b) = (aisle(*stops.keys().next().unwrap_or(&0)), aisle(*stops.keys().last().unwrap_or(&0)));
            let n = trunks.take(a, b + AISLE);
            // Trunks run along the left edge, four levels high.
            (left - (n / 4) as f32 * 1.6, FIRST_LEVEL + (n % 4) as f32 * LEVEL)
        });
        let mut along_trunk = vec![];
        for (a, mut s) in stops {
            let mut low = s.iter().map(|s| s.0.at).fold(f32::MAX, f32::min);
            let high = s.iter().map(|s| s.0.at).fold(f32::MIN, f32::max);
            if let Some((x, _)) = trunk {
                low = low.min(x);
            }
            let n = lanes.entry(a).or_default().take(low, high);
            let (z, y) = (aisle(a) + LANES[n % 2], FIRST_LEVEL + (n / 2) as f32 * LEVEL);
            for (stop, machine, port) in &s {
                let foot = Vector3::new(port.x, port.y, z);
                let top = Vector3::new(port.x, y, z);
                let path = if stop.flow > 0.0 { [*port, foot, top] } else { [top, foot, *port] };
                if let Some(b) = connect(f, input, l.pipe, &path, stop.flow, good) {
                    f.belts_of_machine[*machine].push(b);
                }
            }
            if let Some((x, trunk_y)) = trunk {
                let net: f32 = s.iter().map(|s| s.0.flow).sum();
                let (top, foot) = (Vector3::new(x, trunk_y, z), Vector3::new(x, y, z));
                if (top - foot).length() > 0.1 {
                    connect(f, input, l.pipe, &if net > 0.0 { [foot, top] } else { [top, foot] }, net, good);
                }
                along_trunk.push(Stop { at: z, flow: net });
                s.push((Stop { at: x, flow: -net }, usize::MAX, foot));
            }
            let mut s: Vec<Stop> = s.into_iter().map(|s| s.0).collect();
            if !l.pipe && n < 2 {
                // Only the lowest belts have legs; the others hang on them.
                f.layout.legs.extend((0..=((high - low) / 8.0) as usize).map(|i| Leg {
                    foot: Vector3::new(low + i as f32 * 8.0, 0.0, z),
                    height: y - 0.1,
                    turn: FRAC_PI_2,
                }));
            }
            run(f, input, l.pipe, &mut s, |x| Vector3::new(x, y, z), good);
        }
        if let Some((x, y)) = trunk {
            if delivered != 0.0 {
                along_trunk.push(Stop { at: aisle(0) - 3.0, flow: delivered });
            }
            run(f, input, l.pipe, &mut along_trunk, |z| Vector3::new(x, y, z), good);
        }
    }
}

/// Belts from stop to stop. What flows between two stops is the sum of all before them.
fn run(f: &mut Factory, input: &Input, pipe: bool, stops: &mut [Stop], place: impl Fn(f32) -> Vector3, good: u16) {
    stops.sort_by(|a, b| a.at.total_cmp(&b.at));
    let mut flow = 0.0;
    for pair in stops.windows(2) {
        flow += pair[0].flow;
        let (a, b) = (place(pair[0].at), place(pair[1].at));
        if !pipe {
            f.layout.joints.push(a);
        }
        if (b - a).length() > 0.05 {
            connect(f, input, pipe, &if flow >= 0.0 { [a, b] } else { [b, a] }, flow, good);
        }
    }
    if let (Some(s), false) = (stops.last(), pipe) {
        f.layout.joints.push(place(s.at));
    }
}

fn connect(f: &mut Factory, input: &Input, pipe: bool, path: &[Vector3], flow: f32, good: u16) -> Option<u32> {
    if pipe {
        for p in path.windows(2).filter(|p| (p[1] - p[0]).length() > 0.05) {
            f.layout.rods.push(Rod { kind: RodKind::Pipe, from: p[0], to: p[1] });
        }
        return None;
    }
    // The slowest belt that is fast enough, as a player would build it.
    let flow = flow.abs();
    let fastest = input.belts[input.belts.len() - 1];
    let (_, speed) = input.belts.iter().copied().find(|b| b.0 >= flow * 0.999).unwrap_or(fastest);
    let density = (flow / 60.0 / speed).min(1.0 / input.gap_m);
    let mut number = None;
    if path.len() > 2 {
        number = Some(f.layout.add_belt(path, speed, good));
        f.density.push(density);
    } else {
        let whole = path[1] - path[0];
        let pieces = (whole.length() / LONGEST).ceil().max(1.0);
        for i in 0..pieces as usize {
            let at = |i: usize| path[0] + whole * (i as f32 / pieces);
            number = Some(f.layout.add_belt(&[at(i), at(i + 1)], speed, good));
            f.density.push(density);
        }
    }
    number
}
