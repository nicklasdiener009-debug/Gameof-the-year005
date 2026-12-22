//! Keeps the engine's scene in step with the layout, the states and the camera.

use crate::clock::{wrapped, Cycle};
use crate::goods::{copy, frame, place, place_inside, Goods, OnBelt, Sight, STRIDE};
use crate::grid::{distance, Detail, Grid, Levels, Members, Ranges, Stretch};
use crate::inside::{Inside, Work};
use crate::layout::{BeltState, Layout, RodKind, State};
use crate::looks::{Looks, Sheet, NEAR_CYCLES_PER_METRE};
use crate::mesh::{Mesh, TURNS};
use godot::builtin::{Aabb, Basis, Color, PackedColorArray, PackedFloat32Array, Rid, Transform3D, Variant, Vector3};
use godot::classes::rendering_server::{LightParam, MultimeshTransformFormat, ShadowCastingSetting};
use godot::classes::RenderingServer;
use godot::obj::Singleton;
use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::rc::Rc;
use std::sync::OnceLock;
use std::time::{Duration, Instant};

#[derive(Clone, Copy, Debug)]
pub struct Quality {
    pub ranges: Ranges,
    pub shadows: bool,
    /// Fires that light up what is around them; the nearest ones. The others only glow.
    pub lights: usize,
    pub smoke: bool,
    /// Time per frame for building squares that come nearer. The rest waits for the next frame.
    pub build_time: Duration,
}

impl Default for Quality {
    fn default() -> Self {
        Self {
            ranges: Ranges::default(),
            shadows: true,
            lights: 32,
            smoke: true,
            build_time: Duration::from_micros(1500),
        }
    }
}

/// What the last frame and tick cost and hold.
#[derive(Clone, Copy, Debug, Default)]
pub struct Stats {
    pub draw_groups: usize,
    /// Triangles that are ready to draw all around, without shadows.
    pub machine_triangles: usize,
    pub belt_triangles: usize,
    pub other_triangles: usize,
    pub good_triangles: usize,
    pub goods: usize,
    pub lights: usize,
    pub squares_waiting: usize,
    pub frame_us: u64,
    pub tick_us: u64,
    /// Bytes sent to the graphics card since the last tick.
    pub sent: usize,
}

enum What {
    /// All of one kind and level.
    Machines(Vec<u32>),
    Belts(Vec<Stretch>, Detail),
    Smoke,
    Other,
    /// Simple shapes that nobody sees, only their shadows. Each shadow is drawn several times.
    Shadow,
}

struct Batch {
    copies: Rid,
    instance: Rid,
    what: What,
    triangles: usize,
}

/// A mesh and its triangles.
#[derive(Clone, Copy)]
struct Shape(Rid, usize);

/// `materials`: for simple shapes, and for models with a place on the texture sheet.
fn shape(mesh: &Mesh, materials: [Rid; 2]) -> Shape {
    Shape(mesh.upload(materials[usize::from(!mesh.uv.is_empty())]), mesh.triangles())
}

struct Shown {
    detail: Detail,
    /// Of a small square.
    levels: Levels,
    batches: Vec<Batch>,
}

/// Goods of one shape. Grows when needed, never shrinks.
struct Pile {
    mesh: Rid,
    copies: Rid,
    instance: Rid,
    triangles: usize,
    room: usize,
    buffer: Vec<f32>,
}

#[derive(Clone, Copy)]
struct Drive {
    state: State,
    cycle: Cycle,
    /// When it last started or stopped smoking; negative: long ago.
    switched: f32,
}

#[derive(Clone, Copy, Default)]
struct Run {
    state: BeltState,
    slats: Cycle,
    painted: Cycle,
}

/// Metres per second of goods that move up in a machine. Faster than every belt they come from.
const INSIDE_SPEED: f32 = 1.6;
const FLAME_SIZE: f32 = 0.28;
/// Per chimney, for each level.
const PUFFS: [usize; 4] = [22, 14, 6, 3];
/// No puff lives longer, so after this a switch is forgotten.
const SETTLED: f64 = 10.0;
/// Large far squares that are brought up to date per tick.
const TILES_PER_TICK: usize = 2;
pub const TICK: f64 = 0.05;

/// Fires further away light nothing.
const LIGHT_RANGE: f32 = 60.0;
/// Levels are chosen again after moving this far, in metres.
const STEP: f32 = 1.5;

/// Distance, then what to do.
type Job = (f32, Task);

enum Task {
    /// Too far away for anything.
    Hide(usize),
    /// Draw a large square as one.
    Whole(usize),
    /// Draw a large square as its small ones.
    Split(usize),
    /// Give a small square other levels.
    Cell(u32, Levels),
}

/// Each pair: plain, with the texture sheet.
struct Materials {
    solid: [Rid; 2],
    belt_pieces: [Rid; 2],
    belt_strip: [Rid; 2],
    goods: [Rid; 2],
    smoke: [Rid; 2],
    shaders: Vec<Rid>,
}

impl Materials {
    fn new(sheet: Option<Sheet>, colours: &Variant, goods_range: f32) -> Self {
        let mut shaders = vec![];
        let mut pair = |code: &str| [false, true].map(|textured| material(code, textured, sheet, &mut shaders));
        let belt = include_str!("../shaders/belt.gdshader");
        let m = Self {
            solid: pair(include_str!("../shaders/factory.gdshader")),
            belt_pieces: pair(belt),
            belt_strip: pair(belt),
            goods: pair(include_str!("../shaders/goods.gdshader")),
            smoke: pair(include_str!("../shaders/smoke.gdshader")),
            shaders: vec![],
        };
        for r in [m.belt_pieces, m.belt_strip, m.goods].into_iter().flatten() {
            rs().material_set_param(r, "item_colour", colours);
        }
        for r in [m.belt_pieces, m.belt_strip].into_iter().flatten() {
            rs().material_set_param(r, "goods_range", &Variant::from(goods_range));
        }
        for r in m.belt_pieces {
            rs().material_set_param(r, "cycle_length", &Variant::from(1.0 / NEAR_CYCLES_PER_METRE));
        }
        Self { shaders, ..m }
    }

    fn all(&self) -> impl Iterator<Item = Rid> + '_ {
        [self.solid, self.belt_pieces, self.belt_strip, self.goods, self.smoke].into_iter().flatten()
    }
}

struct Light {
    light: Rid,
    instance: Rid,
    /// Brightness before the flicker; 0 while unused.
    strength: f32,
}

pub struct FactoryView {
    layout: Layout,
    grid: Rc<Grid>,
    quality: Quality,
    scenario: Rid,
    materials: Materials,
    looks: Looks,
    lights: Vec<Light>,
    /// A large square on its way to small ones: those that are ready but still hidden.
    splitting: Option<(usize, Vec<Shown>)>,
    belt_balls: Vec<(Vector3, f32)>,
    ticks: u64,
    /// Of every kind, all levels. Made at the start: making one takes longer than a frame has.
    machine_meshes: Vec<[Shape; 4]>,
    belt_meshes: Vec<Shape>,
    rod_meshes: Vec<[Shape; 2]>,
    joint_meshes: Vec<Shape>,
    leg_meshes: Vec<Shape>,
    puff: Shape,
    piles: Vec<Pile>,
    cells: Vec<Option<Shown>>,
    tiles: Vec<Option<Shown>>,
    drives: Vec<Drive>,
    runs: Vec<Run>,
    /// Goods in the machines near the player.
    insides: BTreeMap<u32, Inside>,
    work: Work,
    raised: BTreeMap<u32, Option<f32>>,
    changed_cells: BTreeSet<u32>,
    changed_tiles: BTreeSet<u32>,
    settling: VecDeque<(f64, u32)>,
    now: f64,
    ticked: f64,
    goods_seen_from: Option<Sight>,
    /// Where levels were last chosen, and whether that is finished.
    chosen_from: Option<Vector3>,
    scratch: Vec<OnBelt>,
    stats: Stats,
}

fn rs() -> godot::obj::Gd<RenderingServer> {
    RenderingServer::singleton()
}

fn material(code: &str, textured: bool, sheet: Option<Sheet>, shaders: &mut Vec<Rid>) -> Rid {
    let mut rs = rs();
    let (shader, material) = (rs.shader_create(), rs.material_create());
    let code = code
        .replace("//SHEET", include_str!("../shaders/sheet.gdshaderinc"))
        .replace("//MOTION", include_str!("../shaders/motion.gdshaderinc"));
    let code = chosen(&code, textured);
    rs.shader_set_code(shader, &code);
    rs.material_set_shader(material, shader);
    if let (true, Some(s)) = (textured, sheet) {
        for (name, texture) in
            [("sheet_colour", s.colour), ("sheet_normal", s.normal), ("sheet_orm", s.orm), ("sheet_glow", s.glow)]
        {
            rs.material_set_param(material, name, &Variant::from(texture));
        }
    }
    shaders.push(shader);
    material
}

/// Keeps the lines meant for this case. The engine does this itself only for shader files.
fn chosen(code: &str, textured: bool) -> String {
    let mut keep = true;
    let mut out = String::with_capacity(code.len());
    for line in code.lines() {
        match line.trim() {
            "#ifdef TEXTURED" => keep = textured,
            "#ifndef TEXTURED" => keep = !textured,
            "#else" => keep = !keep,
            "#endif" => keep = true,
            _ if keep => {
                out.push_str(line);
                out.push('\n');
            }
            _ => {}
        }
    }
    out
}

impl FactoryView {
    /// Draws into the world with this `scenario`. All belts stand still and all machines run at first.
    pub fn new(layout: Layout, looks: Looks, quality: Quality, scenario: Rid) -> Self {
        let mut colours: Vec<Color> = layout.goods.iter().map(|g| g.colour).collect();
        assert!(colours.len() <= 512, "more goods than the shaders have room for");
        colours.resize(512, Color::WHITE);
        let colours = Variant::from(PackedColorArray::from(colours));
        let materials = Materials::new(looks.sheet, &colours, quality.ranges.goods);

        let belt_meshes = [Detail::Near, Detail::Middle, Detail::Far, Detail::Horizon]
            .map(|d| {
                let pieces = d <= looks.belt_pieces_to;
                shape(&looks.belt[d as usize], if pieces { materials.belt_pieces } else { materials.belt_strip })
            })
            .to_vec();
        let solid = |m: &Mesh| shape(m, materials.solid);
        let rod_meshes = looks.pipe.iter().zip(&looks.shaft).map(|(p, s)| [solid(p), solid(s)]).collect();
        let machine_meshes = looks.kinds.iter().map(|k| k.levels.each_ref().map(solid)).collect();
        let joint_meshes = looks.joint.iter().map(solid).collect();
        let leg_meshes = looks.leg.iter().map(solid).collect();
        let mut quad = Mesh::default();
        quad.quad(
            &crate::mesh::paint(Color::WHITE),
            [(-1., -1.), (-1., 1.), (1., 1.), (1., -1.)].map(|(x, y)| Vector3::new(x, y, 0.0)),
        );
        let puff = shape(&quad, materials.smoke);
        let piles = looks
            .goods
            .iter()
            .flatten()
            .map(|mesh| {
                let Shape(mesh, triangles) = shape(mesh, materials.goods);
                let (copies, instance) = (rs().multimesh_create(), rs().instance_create());
                rs().multimesh_set_mesh(copies, mesh);
                rs().instance_set_base(instance, copies);
                rs().instance_set_scenario(instance, scenario);
                // What is out of sight has been left out already.
                rs().instance_set_ignore_culling(instance, true);
                rs().instance_geometry_set_cast_shadows_setting(instance, ShadowCastingSetting::OFF);
                Pile { mesh, copies, instance, triangles, room: 0, buffer: vec![] }
            })
            .collect();
        let lights = (0..quality.lights)
            .map(|_| {
                let (light, instance) = (rs().omni_light_create(), rs().instance_create());
                rs().light_set_color(light, Color::from_rgb(1.0, 0.62, 0.32));
                rs().light_set_param(light, LightParam::RANGE, 7.0);
                rs().instance_set_base(instance, light);
                rs().instance_set_scenario(instance, scenario);
                rs().instance_set_visible(instance, false);
                Light { light, instance, strength: 0.0 }
            })
            .collect();
        let mut view = Self {
            cells: vec![],
            tiles: vec![],
            runs: vec![],
            drives: vec![],
            grid: Rc::new(Grid::new(&Layout::default())),
            layout: Layout::default(),
            quality,
            scenario,
            materials,
            looks,
            lights,
            splitting: None,
            belt_balls: vec![],
            ticks: 0,
            machine_meshes,
            belt_meshes,
            rod_meshes,
            joint_meshes,
            leg_meshes,
            puff,
            piles,
            insides: BTreeMap::new(),
            work: Work::default(),
            raised: BTreeMap::new(),
            changed_cells: BTreeSet::new(),
            changed_tiles: BTreeSet::new(),
            settling: VecDeque::new(),
            now: 0.0,
            ticked: 0.0,
            goods_seen_from: None,
            chosen_from: None,
            scratch: vec![],
            stats: Stats::default(),
        };
        view.lay(layout);
        view
    }

    /// Changes what stands where. What was there keeps its number and its movement. The kinds and
    /// goods must be the ones it began with. Nothing shows until the next `frame` or `arrive`.
    pub fn lay(&mut self, layout: Layout) {
        for t in 0..self.tiles.len() {
            self.clear(t);
        }
        if let Some((_, ready)) = self.splitting.take() {
            ready.into_iter().for_each(|s| self.free(s));
        }
        self.belt_balls = (0..layout.belts.len() as u32)
            .map(|b| {
                let path = layout.path(b);
                let whole = path.iter().fold(Aabb::new(path[0], Vector3::ZERO), |a, &p| a.expand(p));
                (whole.center(), whole.size.length() / 2.0)
            })
            .collect();
        for (i, m) in layout.machines.iter().enumerate().skip(self.drives.len()) {
            self.drives.push(Drive {
                state: State::Running,
                // Machines beside each other don't move in step.
                cycle: Cycle::new(scatter(i as u32), cycles(layout.kinds[m.kind as usize].turns)),
                switched: -1.0,
            });
        }
        self.runs.resize(layout.belts.len(), Run::default());
        self.insides.retain(|m, _| !layout.gone_machines.contains(m));
        let grid = Grid::new(&layout);
        self.cells = grid.cells.iter().map(|_| None).collect();
        self.tiles = grid.tiles.iter().map(|_| None).collect();
        self.grid = Rc::new(grid);
        self.layout = layout;
        self.changed_cells.clear();
        self.changed_tiles.clear();
        self.settling.retain(|s| !self.layout.gone_machines.contains(&s.1));
        (self.chosen_from, self.goods_seen_from) = (None, None);
    }

    pub fn layout(&self) -> &Layout {
        &self.layout
    }

    pub fn stats(&self) -> Stats {
        self.stats
    }

    pub fn set_machine(&mut self, machine: u32, state: State) {
        let m = &mut self.drives[machine as usize];
        if m.state == state {
            return;
        }
        let kind = &self.layout.kinds[self.layout.machines[machine as usize].kind as usize];
        if (m.state == State::Running) != (state == State::Running) {
            m.cycle = m.cycle.with_rate(self.now, if state == State::Running { cycles(kind.turns) } else { 0.0 });
            m.switched = wrapped(self.now) as f32;
            self.settling.push_back((self.now + SETTLED, machine));
        }
        m.state = state;
        self.mark(self.grid.cell_of_machine[machine as usize]);
    }

    /// Holds a machine this many metres above its place while it is put down or taken away.
    /// `None` hides it.
    pub fn raise(&mut self, machine: u32, by: Option<f32>) {
        if by == Some(0.0) {
            self.raised.remove(&machine);
        } else {
            self.raised.insert(machine, by);
        }
        let cell = self.grid.cell_of_machine[machine as usize];
        self.mark(cell);
        // This lasts a tenth of a second, so it can't wait for the next tick.
        if let Some(Some(s)) = self.cells.get(cell as usize) {
            self.refresh(&self.grid.cells[cell as usize], s);
        }
    }

    pub fn set_belt(&mut self, belt: u32, state: BeltState) {
        let r = &mut self.runs[belt as usize];
        if r.state == state {
            return;
        }
        let speed = if state.moving { self.layout.belts[belt as usize].speed as f64 } else { 0.0 };
        r.slats = r.slats.with_rate(self.now, speed * NEAR_CYCLES_PER_METRE as f64);
        r.painted = r.painted.with_rate(self.now, speed * state.goods_per_metre as f64);
        r.state = state;
        for i in 0..self.grid.cells_of_belt[belt as usize].len() {
            self.mark(self.grid.cells_of_belt[belt as usize][i]);
        }
    }

    fn mark(&mut self, cell: u32) {
        // Something that was taken away is in no square.
        if cell == u32::MAX {
            return;
        }
        self.changed_cells.insert(cell);
        self.changed_tiles.insert(self.grid.tile_of_cell[cell as usize]);
    }

    /// Once per simulation tick, after the `set_` calls.
    pub fn tick(&mut self, now: f64, goods: &impl Goods, sight: Sight) {
        let start = Instant::now();
        self.stats.sent = 0;
        self.now = now;
        self.ticked = now;
        while self.settling.front().is_some_and(|s| s.0 <= now) {
            let (_, machine) = self.settling.pop_front().unwrap_or_default();
            let switched = &mut self.drives[machine as usize].switched;
            // It may have switched again since; then a later entry settles it.
            if *switched >= 0.0 && wrapped(now - *switched as f64) >= SETTLED - TICK {
                *switched = -1.0;
                self.mark(self.grid.cell_of_machine[machine as usize]);
            }
        }
        for i in std::mem::take(&mut self.changed_cells) {
            if let Some(s) = &self.cells[i as usize] {
                self.stats.sent += self.refresh(&self.grid.cells[i as usize], s);
            }
        }
        // Far squares hold much more and show little, so they take turns.
        for _ in 0..TILES_PER_TICK {
            while let Some(i) = self.changed_tiles.pop_first() {
                if let Some(s) = &self.tiles[i as usize] {
                    self.stats.sent += self.refresh(&self.grid.tiles[i as usize].all, s);
                    break;
                }
            }
        }
        self.follow_work(goods, sight.eye);
        self.send_goods(goods, sight);
        // Which fires are nearest hardly changes from one tick to the next.
        if self.ticks.is_multiple_of(5) {
            self.place_lights(sight.eye);
        }
        self.ticks += 1;
        for (i, l) in self.lights.iter().enumerate().filter(|(_, l)| l.strength > 0.0) {
            let flicker = 0.85 + 0.15 * (now * 9.0 + i as f64 * 2.4).sin() * (now * 23.0 + i as f64).cos();
            rs().light_set_param(l.light, LightParam::ENERGY, l.strength * flicker as f32);
        }
        self.stats.tick_us = start.elapsed().as_micros() as u64;
    }

    /// Once per picture. `sight` is the camera, with a cone a good deal wider than the picture.
    pub fn frame(&mut self, now: f64, goods: &impl Goods, sight: Sight) {
        let start = Instant::now();
        self.now = now;
        let mut rs = rs();
        let time = Variant::from(wrapped(now) as f32);
        let m = &self.materials;
        for material in m.all() {
            rs.material_set_param(material, "factory_time", &time);
        }
        let part = ((now - self.ticked) / TICK).clamp(0.0, 1.0) as f32;
        for material in m.goods {
            rs.material_set_param(material, "tick_part", &Variant::from(part));
        }
        // A quick turn of the head can't wait for the next tick.
        if self.goods_seen_from.is_some_and(|s| s.ahead.dot(sight.ahead) < 0.985 || (s.eye - sight.eye).length() > 3.0)
        {
            self.send_goods(goods, sight);
        }
        self.choose(sight.eye, Some(start + self.quality.build_time));
        self.stats.frame_us = start.elapsed().as_micros() as u64;
    }

    /// Builds everything around `eye` at once, for arriving somewhere.
    pub fn arrive(&mut self, eye: Vector3) {
        self.choose(eye, None);
    }

    /// Moves the goods inside the machines near the player.
    fn follow_work(&mut self, goods: &impl Goods, eye: Vector3) {
        let range = self.quality.ranges.goods;
        self.insides.retain(|&m, _| (self.layout.machines[m as usize].at - eye).length() < range);
        for c in &self.grid.cells {
            if c.machines.is_empty() || distance(&c.bounds, eye) > range {
                continue;
            }
            for &m in &c.machines {
                let machine = &self.layout.machines[m as usize];
                let ways = &self.looks.kinds[machine.kind as usize].ways;
                if ways.into.is_empty() && ways.out.is_empty() || (machine.at - eye).length() >= range {
                    continue;
                }
                self.work.takes.clear();
                self.work.gives.clear();
                if goods.in_machine(m, &mut self.work) {
                    self.insides.entry(m).or_default().tick(ways, &self.work, INSIDE_SPEED * TICK as f32);
                }
            }
        }
    }

    fn send_goods(&mut self, goods: &impl Goods, sight: Sight) {
        self.goods_seen_from = Some(sight);
        let r = self.quality.ranges;
        self.piles.iter_mut().for_each(|p| p.buffer.clear());
        for c in &self.grid.cells {
            if c.belts.is_empty() || distance(&c.belt_bounds, sight.eye) > r.goods {
                continue;
            }
            if !sight.sees(c.belt_bounds.center(), c.belt_bounds.size.length() / 2.0) {
                continue;
            }
            for &b in &c.belts {
                let (middle, radius) = self.belt_balls[b as usize];
                if (middle - sight.eye).length() > r.goods + radius || !sight.sees(middle, radius) {
                    continue;
                }
                self.scratch.clear();
                goods.on_belt(b, &mut self.scratch);
                let (layout, piles) = (&self.layout, &mut self.piles);
                place(layout, b, &self.scratch, sight.eye, r.goods, |good, far, copy| {
                    let shape = layout.goods[good as usize].shape as usize * 2 + usize::from(far > r.goods_detailed);
                    piles[shape].buffer.extend_from_slice(&copy);
                });
            }
        }
        for (&m, inside) in &self.insides {
            let machine = &self.layout.machines[m as usize];
            if !sight.sees(machine.at + Vector3::UP * 2.0, 5.0) {
                continue;
            }
            for c in &inside.carried {
                let (at, copy) = place_inside(c, machine.at, machine.turn);
                let far = (at - sight.eye).length();
                let shape = self.layout.goods[c.good as usize].shape as usize * 2;
                self.piles[shape + usize::from(far > r.goods_detailed)].buffer.extend_from_slice(&copy);
            }
        }
        let mut rs = rs();
        (self.stats.goods, self.stats.good_triangles) = (0, 0);
        for p in &mut self.piles {
            let count = p.buffer.len() / STRIDE;
            self.stats.goods += count;
            self.stats.good_triangles += count * p.triangles;
            if count > p.room {
                p.room = (count * 3 / 2).next_multiple_of(256);
                make_room(p.copies, p.room as i32);
            }
            rs.multimesh_set_visible_instances(p.copies, count as i32);
            rs.instance_set_visible(p.instance, count > 0);
            if count > 0 {
                p.buffer.resize(p.room * STRIDE, 0.0);
                self.stats.sent += p.buffer.len() * 4;
                send(p.copies, p.buffer.as_slice());
            }
        }
    }

    /// Gives everything its level. Nearest first, until `deadline`.
    fn choose(&mut self, eye: Vector3, deadline: Option<Instant>) {
        if self.chosen_from.is_some_and(|c| (c - eye).length() < STEP) {
            return;
        }
        let r = self.quality.ranges;
        let mut jobs: Vec<Job> = vec![];
        for (i, t) in self.grid.tiles.iter().enumerate() {
            let split = self.cells[t.cells[0] as usize].is_some();
            let shown = if split { Some(Detail::Far) } else { self.tiles[i].as_ref().map(|s| s.detail) };
            let far = distance(&t.all.bounds, eye);
            match r.detail(far, shown) {
                None if shown.is_some() => jobs.push((far, Task::Hide(i))),
                Some(Detail::Horizon) if split || shown.is_none() => jobs.push((far, Task::Whole(i))),
                Some(d) if d < Detail::Horizon && !split => jobs.push((far, Task::Split(i))),
                Some(d) if d < Detail::Horizon => {
                    for &c in &t.cells {
                        let levels = self.levels(c, eye);
                        if self.cells[c as usize].as_ref().is_some_and(|s| s.levels != levels) {
                            jobs.push((distance(&self.grid.cells[c as usize].bounds, eye), Task::Cell(c, levels)));
                        }
                    }
                }
                _ => {}
            }
        }
        jobs.sort_by(|a, b| a.0.total_cmp(&b.0));
        self.stats.squares_waiting = jobs.len();
        for (_, task) in jobs {
            match task {
                Task::Hide(t) => self.clear(t),
                Task::Whole(t) => {
                    self.clear(t);
                    let levels = Levels::default();
                    self.tiles[t] = Some(self.build(true, t, Detail::Horizon, levels));
                }
                Task::Split(t) => {
                    if !self.split(t, eye, deadline) {
                        break;
                    }
                }
                Task::Cell(c, levels) => {
                    let new = self.build(false, c as usize, Detail::Far, levels);
                    if let Some(old) = self.cells[c as usize].replace(new) {
                        self.free(old);
                    }
                }
            }
            self.stats.squares_waiting -= 1;
            if deadline.is_some_and(|d| Instant::now() > d) {
                break;
            }
        }
        // With work left, the next frame looks again.
        self.chosen_from = (self.stats.squares_waiting == 0).then_some(eye);
    }

    /// A large square is whole or split, so its small ones are built out of sight, over several
    /// frames if need be, and then appear together. Returns whether that is done.
    fn split(&mut self, tile: usize, eye: Vector3, deadline: Option<Instant>) -> bool {
        let grid = Rc::clone(&self.grid);
        let cells = &grid.tiles[tile].cells;
        let mut ready = match self.splitting.take() {
            Some((t, ready)) if t == tile => ready,
            Some((_, ready)) => {
                ready.into_iter().for_each(|s| self.free(s));
                vec![]
            }
            None => vec![],
        };
        while ready.len() < cells.len() {
            let c = cells[ready.len()];
            let levels = self.levels(c, eye);
            let shown = self.build(false, c as usize, Detail::Far, levels);
            shown.batches.iter().for_each(|b| rs().instance_set_visible(b.instance, false));
            ready.push(shown);
            if ready.len() < cells.len() && deadline.is_some_and(|d| Instant::now() > d) {
                self.splitting = Some((tile, ready));
                return false;
            }
        }
        self.clear(tile);
        for (&c, shown) in cells.iter().zip(ready) {
            shown.batches.iter().for_each(|b| rs().instance_set_visible(b.instance, true));
            self.cells[c as usize] = Some(shown);
            // States may have changed while it was hidden.
            self.changed_cells.insert(c);
        }
        true
    }

    fn place_lights(&mut self, eye: Vector3) {
        let mut found: Vec<(f32, Vector3)> = vec![];
        for (i, c) in self.grid.cells.iter().enumerate() {
            if self.lights.is_empty() || self.cells[i].is_none() || distance(&c.bounds, eye) > LIGHT_RANGE {
                continue;
            }
            for &m in &c.machines {
                let machine = &self.layout.machines[m as usize];
                let lights = &self.looks.kinds[machine.kind as usize].lights;
                if self.drives[m as usize].state == State::Running {
                    let places = lights.iter().map(|l| machine.at + l.rotated(Vector3::UP, machine.turn));
                    found.extend(places.map(|p| ((p - eye).length(), p)).filter(|p| p.0 < LIGHT_RANGE));
                }
            }
        }
        found.sort_by(|a, b| a.0.total_cmp(&b.0));
        self.stats.lights = found.len().min(self.lights.len());
        // Lights at the edge are dim, so that nobody sees them come and go.
        let edge = if found.len() > self.lights.len() { found[self.lights.len()].0 } else { LIGHT_RANGE };
        let mut found = found.into_iter();
        for l in &mut self.lights {
            let place = found.next();
            l.strength = place.map_or(0.0, |(far, _)| 2.2 * ((edge - far) / (edge * 0.3)).clamp(0.0, 1.0));
            rs().instance_set_visible(l.instance, l.strength > 0.0);
            if let Some((_, at)) = place {
                rs().instance_set_transform(l.instance, Transform3D::new(Basis::IDENTITY, at));
            }
        }
    }

    fn levels(&self, cell: u32, eye: Vector3) -> Levels {
        let now = self.cells[cell as usize].as_ref().map(|s| &s.levels);
        Levels::new(&self.layout, &self.grid.cells[cell as usize], &self.quality.ranges, eye, now)
    }

    fn clear(&mut self, tile: usize) {
        self.hide_tile(tile);
        for c in self.grid.tiles[tile].cells.clone() {
            if let Some(s) = self.cells[c as usize].take() {
                self.free(s);
            }
        }
    }

    fn hide_tile(&mut self, tile: usize) {
        if let Some(s) = self.tiles[tile].take() {
            self.free(s);
        }
    }

    fn free(&mut self, s: Shown) {
        for b in s.batches {
            self.count(&b, false);
            rs().free_rid(b.instance);
            rs().free_rid(b.copies);
        }
    }

    fn count(&mut self, b: &Batch, add: bool) {
        let s = &mut self.stats;
        let mut unseen = 0;
        let to = match b.what {
            What::Machines(_) => &mut s.machine_triangles,
            What::Belts(..) => &mut s.belt_triangles,
            What::Shadow => &mut unseen,
            _ => &mut s.other_triangles,
        };
        if add {
            *to += b.triangles;
            s.draw_groups += 1;
        } else {
            *to = to.saturating_sub(b.triangles);
            s.draw_groups -= 1;
        }
    }

    fn machine_shape(&self, kind: u16, detail: Detail) -> Shape {
        self.machine_meshes[kind as usize][detail as usize]
    }

    fn build(&mut self, whole_tile: bool, index: usize, detail: Detail, levels: Levels) -> Shown {
        // Members never change; this ends the borrow of `self`.
        let grid = Rc::clone(&self.grid);
        let members = if whole_tile { &grid.tiles[index].all } else { &grid.cells[index] };
        let level = |of: &[Detail], i: usize| of.get(i).copied().unwrap_or(detail);
        let simple_shadows = self.quality.shadows && !whole_tile && !levels.is_far();
        let mut wanted: Vec<(Shape, Vec<f32>, What)> = vec![];

        let mut machines: BTreeMap<(u16, Detail), Vec<u32>> = BTreeMap::new();
        for (i, &m) in members.machines.iter().enumerate() {
            let kind = self.layout.machines[m as usize].kind;
            machines.entry((kind, level(&levels.machines, i))).or_default().push(m);
            if simple_shadows {
                machines.entry((kind, Detail::Horizon)).or_default().push(m);
            }
        }
        for ((kind, d), list) in machines {
            if simple_shadows && d == Detail::Horizon {
                wanted.push((self.machine_shape(kind, Detail::Far), self.machine_buffer(&list), What::Shadow));
            } else {
                wanted.push((self.machine_shape(kind, d), self.machine_buffer(&list), What::Machines(list)));
            }
        }
        let mut stretches: BTreeMap<Detail, Vec<Stretch>> = BTreeMap::new();
        for (i, &s) in members.stretches.iter().enumerate() {
            stretches.entry(level(&levels.stretches, i)).or_default().push(s);
        }
        for (d, list) in stretches {
            wanted.push((self.belt_meshes[d as usize], self.belt_buffer(&list, d), What::Belts(list, d)));
        }
        if simple_shadows {
            let shape = self.belt_meshes[Detail::Far as usize];
            wanted.push((shape, self.belt_buffer(&members.stretches, Detail::Far), What::Shadow));
        }
        // The rest has few triangles, so the most detailed level in the square serves all of it.
        let best = levels.machines.iter().chain(&levels.stretches).min().copied().unwrap_or(detail) as usize;
        for (shaft, kind) in [RodKind::Pipe, RodKind::Shaft].into_iter().enumerate() {
            // A shaft is thinner than a pixel from here.
            if detail < Detail::Horizon || kind == RodKind::Pipe {
                wanted.push((self.rod_meshes[best][shaft], self.rod_buffer(members, kind), What::Other));
            }
        }
        if detail < Detail::Horizon {
            wanted.push((self.joint_meshes[best], self.joint_buffer(members), What::Other));
            wanted.push((self.leg_meshes[best], self.leg_buffer(members), What::Other));
        }
        if self.quality.smoke {
            let puffs = PUFFS[best];
            wanted.push((self.puff, self.smoke_buffer(members, puffs), What::Smoke));
        }
        let mut batches = vec![];
        for (shape, buffer, what) in wanted {
            if buffer.is_empty() {
                continue;
            }
            let shadow = match what {
                What::Shadow => ShadowCastingSetting::SHADOWS_ONLY,
                What::Smoke => ShadowCastingSetting::OFF,
                What::Machines(_) | What::Belts(..) if simple_shadows => ShadowCastingSetting::OFF,
                _ if self.quality.shadows && !whole_tile => ShadowCastingSetting::ON,
                _ => ShadowCastingSetting::OFF,
            };
            let b = batch(shape, &buffer, members.bounds, self.scenario, shadow, what);
            self.count(&b, true);
            batches.push(b);
        }
        Shown { detail, levels, batches }
    }

    /// Sends states again; places never change. Returns the bytes sent.
    fn refresh(&self, members: &Members, shown: &Shown) -> usize {
        let mut sent = 0;
        for b in &shown.batches {
            let buffer = match &b.what {
                What::Machines(list) => self.machine_buffer(list),
                What::Belts(list, detail) => self.belt_buffer(list, *detail),
                What::Smoke => {
                    let best = shown.levels.machines.iter().chain(&shown.levels.stretches).min();
                    self.smoke_buffer(members, PUFFS[best.copied().unwrap_or(shown.detail) as usize])
                }
                What::Other | What::Shadow => continue,
            };
            sent += buffer.len() * 4;
            send(b.copies, buffer.as_slice());
        }
        sent
    }

    fn machine_buffer(&self, machines: &[u32]) -> Vec<f32> {
        let mut out = Vec::with_capacity(machines.len() * STRIDE);
        for &i in machines {
            let (m, d) = (&self.layout.machines[i as usize], &self.drives[i as usize]);
            let (s, c) = m.turn.sin_cos();
            let (x, z) = (Vector3::new(c, 0.0, -s), Vector3::new(s, 0.0, c));
            // The shader takes 0 for things that never sag.
            let switched = if d.switched < 0.0 { -1.0 } else { d.switched + 1.0 };
            let raised = self.raised.get(&i).copied().unwrap_or(Some(0.0));
            let (x, up, z) = if raised.is_some() { (x, Vector3::UP, z) } else { Default::default() };
            let at = m.at + Vector3::UP * raised.unwrap_or(0.0);
            out.extend(copy(x, up, z, at, [d.cycle.phase, d.cycle.rate, d.state as u8 as f32, switched]));
        }
        out
    }

    fn belt_buffer(&self, stretches: &[Stretch], detail: Detail) -> Vec<f32> {
        let mut out = Vec::with_capacity(stretches.len() * STRIDE);
        for s in stretches {
            let (belt, run) = (&self.layout.belts[s.belt as usize], &self.runs[s.belt as usize]);
            let path = self.layout.path(s.belt);
            let part = s.part as usize;
            let before: f32 = path[..=part].windows(2).map(|p| (p[1] - p[0]).length()).sum();
            let length = (path[part + 1] - path[part]).length();
            let (x, y, z) = frame((path[part + 1] - path[part]) / length.max(1e-6));
            let turn = |i: usize| if (1..path.len() - 1).contains(&i) { turn_at(path, i) } else { 0.0 };
            let (first, last) = (turn(part), turn(part + 1));
            let laid = detail <= self.looks.belt_pieces_to;
            let density = run.state.goods_per_metre;
            let (cycle, per_metre) = if laid { (run.slats, NEAR_CYCLES_PER_METRE) } else { (run.painted, density) };
            let pieces = if laid { length.round().max(1.0) } else { 1.0 };
            for i in 0..pieces as usize {
                let cut = cut(if i == 0 { first } else { 0.0 }, if i + 1 == pieces as usize { last } else { 0.0 });
                let start = length * i as f32 / pieces;
                let phase = (cycle.phase - (before + start) * per_metre).rem_euclid(1.0);
                let free = [phase, cycle.rate, belt.good as f32 + cut, density];
                out.extend(copy(x, y, z * (length / pieces), path[part] + z * start, free));
            }
        }
        out
    }

    fn rod_buffer(&self, members: &Members, kind: RodKind) -> Vec<f32> {
        let mut out = vec![];
        for r in members.rods.iter().map(|&i| &self.layout.rods[i as usize]).filter(|r| r.kind == kind) {
            let length = (r.to - r.from).length();
            let (x, y, z) = frame((r.to - r.from) / length.max(1e-6));
            out.extend(copy(x, y, z * length, r.from, [0.0, Cycle::new(0.0, cycles(1.0)).rate, 0.0, 0.0]));
        }
        out
    }

    fn joint_buffer(&self, members: &Members) -> Vec<f32> {
        let mut out = vec![];
        for &j in &members.joints {
            let free = [scatter(j) as f32, Cycle::new(0.0, cycles(1.0)).rate, 0.0, 0.0];
            out.extend(copy(Vector3::RIGHT, Vector3::UP, Vector3::BACK, self.layout.joints[j as usize], free));
        }
        out
    }

    fn leg_buffer(&self, members: &Members) -> Vec<f32> {
        let mut out = vec![];
        for l in members.legs.iter().map(|&i| &self.layout.legs[i as usize]) {
            let (s, c) = l.turn.sin_cos();
            let (x, z) = (Vector3::new(c, 0.0, -s), Vector3::new(s, 0.0, c));
            out.extend(copy(x, Vector3::UP * l.height, z, l.foot, [0.0; 4]));
        }
        out
    }

    fn smoke_buffer(&self, members: &Members, puffs: usize) -> Vec<f32> {
        let mut out = vec![];
        let flames = if puffs > PUFFS[Detail::Far as usize] { puffs } else { 0 };
        for &i in &members.machines {
            let (m, d) = (&self.layout.machines[i as usize], &self.drives[i as usize]);
            let kind = &self.layout.kinds[m.kind as usize];
            let on = if d.state == State::Running { 1.0 } else { 0.0 };
            for fire in &self.looks.kinds[m.kind as usize].fires {
                let at = m.at + fire.rotated(Vector3::UP, m.turn);
                for p in 0..flames {
                    let start = (scatter(i) as f32 + p as f32 / flames as f32).fract();
                    let free = [start, d.switched, on, -FLAME_SIZE];
                    out.extend(copy(Vector3::RIGHT, Vector3::UP, Vector3::BACK, at, free));
                }
            }
            for mouth in &self.looks.kinds[m.kind as usize].smoke {
                let at = m.at + mouth.rotated(Vector3::UP, m.turn);
                for p in 0..puffs {
                    let start = (scatter(i) as f32 + p as f32 / puffs as f32).fract();
                    let size = (kind.size.x * 0.16).clamp(0.8, 3.0);
                    out.extend(copy(Vector3::RIGHT, Vector3::UP, Vector3::BACK, at, [start, d.switched, on, size]));
                }
            }
        }
        out
    }
}

/// By how many radians the path turns to its own side at this point, seen from above.
fn turn_at(path: &[Vector3], i: usize) -> f32 {
    let (a, b) = (path[i] - path[i - 1], path[i + 1] - path[i]);
    (a.z * b.x - a.x * b.z).atan2(a.x * b.x + a.z * b.z)
}

/// Belt pieces in a bend are cut slanted at both ends, so that they meet without a gap. This is how
/// much, in half turns up to CUT_MOST, as two numbers from 0 to 62 behind the point; 31 is straight.
fn cut(first: f32, last: f32) -> f32 {
    let number = |turn: f32| {
        let half = turn / 2.0;
        // Sharper than this is no bend but a corner.
        if half.abs() > CUT_MOST {
            31.0
        } else {
            (half / CUT_MOST * 31.0).round() + 31.0
        }
    };
    (number(first) * 64.0 + number(last)) / 4096.0
}

/// Radians. The belt shader knows the same number.
const CUT_MOST: f32 = 0.2;

impl Drop for FactoryView {
    fn drop(&mut self) {
        for s in self.cells.iter_mut().chain(&mut self.tiles).filter_map(Option::take).collect::<Vec<_>>() {
            self.free(s);
        }
        if let Some((_, ready)) = self.splitting.take() {
            ready.into_iter().for_each(|s| self.free(s));
        }
        let mut rs = rs();
        for p in &self.piles {
            [p.instance, p.copies, p.mesh].into_iter().for_each(|r| rs.free_rid(r));
        }
        for l in &self.lights {
            [l.instance, l.light].into_iter().for_each(|r| rs.free_rid(r));
        }
        let meshes =
            self.machine_meshes.iter().flatten().chain(&self.belt_meshes).chain(self.rod_meshes.iter().flatten());
        for m in meshes.chain(&self.joint_meshes).chain(&self.leg_meshes).chain([&self.puff]) {
            rs.free_rid(m.0);
        }
        self.materials.all().chain(self.materials.shaders.iter().copied()).for_each(|r| rs.free_rid(r));
    }
}

fn cycles(turns_per_second: f32) -> f64 {
    (turns_per_second / TURNS) as f64
}

/// A number from 0 to 1 that looks random but is always the same for the same thing.
fn scatter(i: u32) -> f64 {
    (i as f64 * 0.618_033_988_749_895).fract()
}

/// The simple renderer mixes up the free values with a colour that isn't there, so there it gets one.
fn needs_colour() -> bool {
    static ANSWER: OnceLock<bool> = OnceLock::new();
    *ANSWER.get_or_init(|| rs().get_current_rendering_method() == "gl_compatibility")
}

fn make_room(copies: Rid, count: i32) {
    rs().multimesh_allocate_data_ex(copies, count, MultimeshTransformFormat::TRANSFORM_3D)
        .color_format(needs_colour())
        .custom_data_format(true)
        .done();
}

fn send(copies: Rid, buffer: &[f32]) {
    let numbers = if needs_colour() {
        let with_white = |c: &[f32]| [&c[..12], &[1.0; 4], &c[12..]].concat();
        buffer.chunks(STRIDE).flat_map(with_white).collect()
    } else {
        PackedFloat32Array::from(buffer)
    };
    rs().multimesh_set_buffer(copies, &numbers);
}

fn batch(shape: Shape, buffer: &[f32], bounds: Aabb, scenario: Rid, shadow: ShadowCastingSetting, what: What) -> Batch {
    let mut rs = rs();
    let count = buffer.len() / STRIDE;
    let (copies, instance) = (rs.multimesh_create(), rs.instance_create());
    rs.multimesh_set_mesh(copies, shape.0);
    make_room(copies, count as i32);
    // Otherwise the engine walks through all copies to find their box, each time they change.
    rs.multimesh_set_custom_aabb(copies, bounds);
    send(copies, buffer);
    rs.instance_set_base(instance, copies);
    rs.instance_set_scenario(instance, scenario);
    rs.instance_set_transform(instance, Transform3D::IDENTITY);
    rs.instance_geometry_set_cast_shadows_setting(instance, shadow);
    Batch { copies, instance, what, triangles: count * shape.1 }
}

#[cfg(test)]
mod tests {
    use super::{chosen, cut, turn_at};
    use godot::builtin::Vector3;

    #[test]
    fn bends_are_cut_by_half_their_turn() {
        let v = Vector3::new;
        // A belt along z has its side along x.
        let path = [Vector3::ZERO, v(0.0, 0.0, 1.0), v(0.2, 0.0, 2.0)];
        assert!((turn_at(&path, 1) - 0.2_f32.atan2(1.0)).abs() < 1e-5);
        assert_eq!(cut(0.0, 0.0), (31.0 * 64.0 + 31.0) / 4096.0);
        assert_eq!(cut(0.4, -0.4), (62.0 * 64.0) / 4096.0);
        assert_eq!(cut(1.5, 0.0), cut(0.0, 0.0));
        // Survives beside the largest item number.
        assert_eq!((511.0 + cut(0.1, 0.2)) - 511.0, cut(0.1, 0.2));
    }

    #[test]
    fn shaders_come_in_two_kinds() {
        let code = "a\n#ifdef TEXTURED\nb\n#else\nc\n#endif\n\t#ifndef TEXTURED\nd\n#endif\ne";
        assert_eq!(chosen(code, true), "a\nb\ne\n");
        assert_eq!(chosen(code, false), "a\nc\nd\ne\n");
    }
}
