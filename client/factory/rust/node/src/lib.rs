//! `FactoryDrawing`: machines, belts with goods, shafts, fire and smoke for any scene.
//!
//! Goods run by themselves here. The client core takes that over once it hands out belt states.

use ff_factory_view::goods::{Goods, OnBelt, Sight};
use ff_factory_view::grid::Ranges;
use ff_factory_view::layout::{BeltState, Good, Kind, Layout, Leg, Machine, Rod, RodKind, Roof, State};
use ff_factory_view::looks::{Looks, Sheet};
use ff_factory_view::model::{self, Model};
use ff_factory_view::parts::Triangles;
use ff_factory_view::view::{FactoryView, Quality, TICK};
use godot::classes::{ArrayMesh, Camera3D, DirAccess, FileAccess, ResourceLoader, Texture2D};
use godot::prelude::*;
use std::collections::BTreeMap;
use std::f32::consts::PI;

/// Middle line of a corner, in metres.
const CORNER: f32 = 1.5;
/// Metres between the legs of a belt.
const LEGS: f32 = 3.0;

struct Library;

#[gdextension]
unsafe impl ExtensionLibrary for Library {}

/// Goods at even distances that never stop, except with their belt.
#[derive(Default)]
struct Running {
    lengths: Vec<f32>,
    speeds: Vec<f32>,
    goods: Vec<u16>,
    density: Vec<f32>,
    /// How far each belt has moved in all.
    travelled: Vec<f64>,
    moving: Vec<bool>,
}

impl Goods for Running {
    fn on_belt(&self, belt: u32, out: &mut Vec<OnBelt>) {
        let b = belt as usize;
        if self.density[b] <= 0.0 {
            return;
        }
        let gap = 1.0 / self.density[b];
        let moved = if self.moving[b] { self.speeds[b] * TICK as f32 } else { 0.0 };
        let mut at = self.travelled[b].rem_euclid(gap as f64) as f32;
        while at < self.lengths[b] {
            out.push(OnBelt { at, moved, good: self.goods[b] });
            at += gap;
        }
    }
}

#[derive(GodotClass)]
#[class(init, base = Node3D)]
struct FactoryDrawing {
    base: Base<Node3D>,
    /// Metres up to which machines and belts have full, middle and low detail.
    #[export]
    #[init(val = 25.0)]
    near: f32,
    #[export]
    #[init(val = 80.0)]
    middle: f32,
    #[export]
    #[init(val = 200.0)]
    far: f32,
    /// Fires that light their surroundings at the same time.
    #[export]
    #[init(val = 32)]
    lights: i32,
    #[export]
    #[init(val = 0.0)]
    ground: f32,

    models: BTreeMap<String, Model>,
    /// Keeps the pictures alive for as long as they are used.
    pictures: Vec<Gd<Texture2D>>,
    layout: Layout,
    states: Vec<State>,
    running: Running,
    view: Option<FactoryView>,
    now: f64,
    ticks: u64,
}

#[godot_api]
impl INode3D for FactoryDrawing {
    fn process(&mut self, delta: f64) {
        let Some(camera) = self.base().get_viewport().and_then(|v| v.get_camera_3d()) else { return };
        let sight = sight(&camera);
        let Some(view) = &mut self.view else { return };
        self.now += delta;
        let due = (self.now / TICK) as u64;
        if due > self.ticks {
            let passed = (due - self.ticks) as f64 * TICK;
            self.ticks = due;
            for (b, travelled) in self.running.travelled.iter_mut().enumerate() {
                if self.running.moving[b] {
                    *travelled += self.running.speeds[b] as f64 * passed;
                }
            }
            view.tick(due as f64 * TICK, &self.running, sight);
        }
        view.frame(self.now, &self.running, sight);
    }

    fn exit_tree(&mut self) {
        self.view = None;
    }
}

/// The cone around the picture's corners, and 15 degrees more for turns between two ticks.
fn sight(camera: &Gd<Camera3D>) -> Sight {
    let place = camera.get_camera_transform();
    let size = camera.get_viewport().map_or(Vector2::ONE, |v| v.get_visible_rect().size);
    let up = (camera.get_fov() / 360.0 * PI).tan();
    let half_angle = (up * (1.0_f32 + (size.x / size.y).powi(2)).sqrt()).atan() + PI / 12.0;
    Sight { eye: place.origin, ahead: -place.basis.col_c(), half_angle }
}

#[godot_api]
impl FactoryDrawing {
    /// Reads every .glb in a folder, and the texture sheet kit_colour, kit_normal, kit_orm and
    /// kit_glow (.png) from it. Returns what went wrong, or nothing.
    #[func]
    fn load_models(&mut self, folder: GString) -> GString {
        self.read_folder(&folder.to_string()).err().map_or_else(GString::new, |e| GString::from(e.as_str()))
    }

    /// The names of the models that are there.
    #[func]
    fn names(&self) -> PackedStringArray {
        self.models.keys().map(|k| GString::from(k.as_str())).collect()
    }

    /// Gives every machine of this model a fire, at a place inside it, unless the model marks its own.
    #[func]
    fn fire_in(&mut self, id: GString, at: Vector3) {
        match self.models.get_mut(&id.to_string()) {
            Some(model) if model.fires.is_empty() => {
                model.fires.push(at);
                model.lights.push(at);
            }
            Some(_) => {}
            None => godot_error!("There is no model called {id}"),
        }
    }

    /// Places the model called `id`; turn in radians. Returns its number, or -1 if there is no such model.
    #[func]
    fn machine(&mut self, id: GString, at: Vector3, turn: f32) -> i64 {
        let id = id.to_string();
        let Some(model) = self.models.get(&id) else {
            godot_error!("There is no model called {id}");
            return -1;
        };
        let kind = self.layout.kinds.iter().position(|k| k.id == id).unwrap_or_else(|| {
            let kind = Kind { id: id.clone(), size: model.size(), roof: Roof::Slate, chimneys: 0, turns: 0.25 };
            self.layout.kinds.push(kind);
            self.layout.kinds.len() - 1
        });
        self.layout.machines.push(Machine { kind: kind as u16, at, turn });
        self.states.push(State::Running);
        self.states.len() as i64 - 1
    }

    /// A belt or lift through these points, with legs to the ground and round corners. The surface
    /// lies on the points.
    #[func]
    fn belt(&mut self, points: PackedVector3Array, speed: f32, item: GString, goods_per_metre: f32) -> i64 {
        // Two points in the same place have no direction between them.
        let mut path: Vec<Vector3> = points.to_vec();
        path.dedup_by(|a, b| (*a - *b).length() < 0.01);
        if path.len() < 2 || path.len() > u16::MAX as usize {
            godot_error!("A belt needs at least two different points");
            return -1;
        }
        let path = rounded(&path);
        let model = format!("item_{item}");
        let shape = self.models.keys().filter(|k| k.starts_with("item_")).position(|k| *k == model);
        if shape.is_none() {
            godot_error!("There is no model called {model}");
        }
        let shape = shape.unwrap_or(0) as u8;
        // Painted on far belts.
        let colour = Color::from_rgb(0.42, 0.33, 0.27);
        let good = self.layout.goods.iter().position(|g| g.shape == shape).unwrap_or_else(|| {
            self.layout.goods.push(Good { shape, colour });
            self.layout.goods.len() - 1
        });
        self.add_legs(&path);
        let r = &mut self.running;
        r.lengths.push(path.windows(2).map(|p| (p[1] - p[0]).length()).sum());
        r.speeds.push(speed.max(0.0));
        r.goods.push(good as u16);
        r.density.push(goods_per_metre.clamp(0.0, 10.0));
        r.travelled.push(0.0);
        r.moving.push(true);
        self.layout.add_belt(&path, speed.max(0.0), good as u16) as i64
    }

    /// A drive shaft between two points, with its supports.
    #[func]
    fn shaft(&mut self, from: Vector3, to: Vector3) {
        // One model is 2 m long.
        let pieces = ((to - from).length() / 2.0).round().max(1.0);
        let step = (to - from) / pieces;
        for i in 0..pieces as usize {
            let from = from + step * i as f32;
            self.layout.rods.push(Rod { kind: RodKind::Shaft, from, to: from + step });
        }
    }

    #[func]
    fn pipe(&mut self, from: Vector3, to: Vector3) {
        self.layout.rods.push(Rod { kind: RodKind::Pipe, from, to });
    }

    /// Splitter, merger or corner.
    #[func]
    fn joint(&mut self, at: Vector3) {
        self.layout.joints.push(at);
    }

    /// Shows everything placed so far. Call it again after changes.
    #[func]
    fn build(&mut self) {
        self.view = None;
        let Some(world) = self.base().get_world_3d() else {
            godot_error!("Add the node to a scene before building");
            return;
        };
        for b in 0..self.layout.belts.len() {
            let start = self.layout.path(b as u32)[0];
            self.layout.belts[b].fed = self.layout.machines.iter().any(|m| {
                let size = self.layout.kinds[m.kind as usize].size;
                let at = (start - m.at).rotated(Vector3::UP, -m.turn);
                at.x.abs() < size.x / 2.0 + 0.3 && at.z.abs() < size.z / 2.0 + 0.3
            });
        }
        let layout = self.layout.clone();
        let mut looks = Looks::simple(&layout, Triangles([60; 4]));
        looks.kinds = layout.kinds.iter().filter_map(|k| self.models.get(&k.id).cloned()).collect();
        looks.use_kit(|name| self.models.get(name));
        let goods: Vec<&Model> = self.models.iter().filter(|m| m.0.starts_with("item_")).map(|m| m.1).collect();
        if !goods.is_empty() {
            looks.goods = goods.iter().map(|g| [g.levels[0].clone(), g.levels[1].clone()]).collect();
        }
        if let [colour, normal, orm, glow] = &self.pictures[..] {
            let [colour, normal, orm, glow] = [colour, normal, orm, glow].map(|p| p.get_rid());
            looks.sheet = Some(Sheet { colour, normal, orm, glow });
        }
        let quality = Quality {
            ranges: Ranges {
                near: self.near,
                middle: self.middle,
                far: self.far,
                goods: self.middle * 1.15,
                ..Default::default()
            },
            lights: self.lights.max(0) as usize,
            ..Default::default()
        };
        let mut view = FactoryView::new(layout, looks, quality, world.get_scenario());
        for (m, &s) in self.states.iter().enumerate() {
            view.set_machine(m as u32, s);
        }
        for b in 0..self.running.moving.len() {
            view.set_belt(b as u32, self.belt_state(b));
        }
        if let Some(camera) = self.base().get_viewport().and_then(|v| v.get_camera_3d()) {
            view.arrive(camera.get_global_position());
        }
        self.view = Some(view);
        (self.now, self.ticks) = (0.0, 0);
    }

    /// `state`: running, waiting, blocked or no_power.
    #[func]
    fn set_machine(&mut self, machine: i64, state: GString) {
        let state = match state.to_string().as_str() {
            "running" => State::Running,
            "waiting" => State::Waiting,
            "blocked" => State::Blocked,
            "no_power" => State::NoPower,
            other => return godot_error!("A machine can't be {other}"),
        };
        let Some(s) = self.states.get_mut(machine as usize) else {
            return godot_error!("There is no machine {machine}");
        };
        *s = state;
        if let Some(view) = &mut self.view {
            view.set_machine(machine as u32, state);
        }
    }

    #[func]
    fn set_belt(&mut self, belt: i64, moving: bool) {
        let Some(m) = self.running.moving.get_mut(belt as usize) else {
            return godot_error!("There is no belt {belt}");
        };
        *m = moving;
        let state = self.belt_state(belt as usize);
        if let Some(view) = &mut self.view {
            view.set_belt(belt as u32, state);
        }
    }

    /// The most detailed level of a model, standing still, with its material. For previews.
    #[func]
    fn mesh(&self, id: GString) -> Option<Gd<ArrayMesh>> {
        let model = self.models.get(&id.to_string())?;
        Some(model.levels[0].preview(&self.pictures))
    }

    /// Draw groups, goods in view, lights, and time per frame and tick in microseconds.
    #[func]
    fn stats(&self) -> VarDictionary {
        let s = self.view.as_ref().map(|v| v.stats()).unwrap_or_default();
        let mut d = VarDictionary::new();
        for (name, n) in [
            ("groups", s.draw_groups as i64),
            ("goods", s.goods as i64),
            ("lights", s.lights as i64),
            ("frame_us", s.frame_us as i64),
            ("tick_us", s.tick_us as i64),
        ] {
            d.set(name, n);
        }
        d
    }
}

/// Corners between flat stretches become arcs of short straight pieces.
fn rounded(path: &[Vector3]) -> Vec<Vector3> {
    let mut out = vec![path[0]];
    for c in path.windows(3) {
        let (back, on) = (c[0] - c[1], c[2] - c[1]);
        let angle = PI - back.angle_to(on);
        let flat = |v: Vector3| v.y.abs() < 0.01;
        if !(0.2..=2.5).contains(&angle) || !flat(back) || !flat(on) {
            out.push(c[1]);
            continue;
        }
        // From the corner to where the arc starts; the next corner needs its half too.
        let reach = (CORNER * (angle / 2.0).tan()).min(back.length() * 0.49).min(on.length() * 0.49);
        let (from, to) = (c[1] + back.normalized() * reach, c[1] + on.normalized() * reach);
        let pieces = (angle / (PI / 12.0) - 0.01).ceil() as usize;
        let half = angle / 2.0;
        let middle = c[1] + (back.normalized() + on.normalized()).normalized() * (reach / half.sin());
        for i in 0..=pieces {
            out.push(middle + (from - middle).slerp(to - middle, i as f32 / pieces as f32));
        }
    }
    out.push(path[path.len() - 1]);
    out
}

impl FactoryDrawing {
    /// A leg every 3 m, wherever the belt hangs above the ground.
    fn add_legs(&mut self, path: &[Vector3]) {
        let mut next = 1.0;
        for p in path.windows(2) {
            let along = p[1] - p[0];
            let flat = along.x.hypot(along.z);
            // What is nearly upright is a lift, which stands by itself.
            if flat < along.y.abs() {
                continue;
            }
            while next < flat {
                let foot = p[0] + along * (next / flat);
                let height = foot.y - self.ground;
                if height > 0.4 {
                    let foot = Vector3::new(foot.x, self.ground, foot.z);
                    self.layout.legs.push(Leg { foot, height, turn: along.x.atan2(along.z) });
                }
                next += LEGS;
            }
            next -= flat;
        }
    }

    fn belt_state(&self, belt: usize) -> BeltState {
        BeltState { moving: self.running.moving[belt], goods_per_metre: self.running.density[belt] }
    }

    fn read_folder(&mut self, folder: &str) -> Result<(), String> {
        for file in DirAccess::get_files_at(folder).as_slice() {
            let file = file.to_string();
            let Some(name) = file.strip_suffix(".glb") else { continue };
            let bytes = FileAccess::get_file_as_bytes(&format!("{folder}/{file}"));
            let model = model::read(bytes.as_slice()).map_err(|e| format!("{file}: {e}"))?;
            self.models.insert(name.to_string(), model);
        }
        if self.models.is_empty() {
            return Err(format!("{folder} has no models"));
        }
        self.pictures.clear();
        for part in ["colour", "normal", "orm", "glow"] {
            let path = format!("{folder}/kit_{part}.png");
            let picture = ResourceLoader::singleton().load(&path).and_then(|r| r.try_cast::<Texture2D>().ok());
            self.pictures.push(picture.ok_or(format!("{path} is missing or not imported"))?);
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_corner_becomes_an_arc() {
        let v = Vector3::new;
        let path = rounded(&[v(0., 1., 0.), v(0., 1., 10.), v(10., 1., 10.)]);
        assert_eq!(path.len(), 9);
        assert!((path[1] - v(0., 1., 8.5)).length() < 1e-3 && (path[7] - v(1.5, 1., 10.)).length() < 1e-3);
        for p in &path[1..8] {
            assert!(((*p - v(1.5, 1., 8.5)).length() - 1.5).abs() < 1e-3);
        }
    }

    #[test]
    fn slopes_keep_their_bend() {
        let v = Vector3::new;
        let path = [v(0., 1., 0.), v(0., 1., 5.), v(0., 4., 10.)];
        assert_eq!(rounded(&path), path);
    }
}
