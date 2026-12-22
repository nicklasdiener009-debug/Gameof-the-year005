//! `FactoryDrawing`: machines, belts with goods, shafts, fire and smoke for any scene.
//!
//! Goods and machines run by themselves here, see `yard`. The client core takes that over.

use ff_factory_view::goods::Sight;
use ff_factory_view::grid::Ranges;
use ff_factory_view::inside::Way;
use ff_factory_view::layout::{BeltState, Good, Kind, Layout, Leg, Machine, Rod, RodKind, Roof, State};
use ff_factory_view::looks::{Looks, Sheet};
use ff_factory_view::model::{self, Model};
use ff_factory_view::parts::Triangles;
use ff_factory_view::view::{FactoryView, Quality, TICK};
use godot::classes::{ArrayMesh, Camera3D, DirAccess, FileAccess, ResourceLoader, Texture2D};
use godot::prelude::*;
use std::collections::BTreeMap;
use std::f32::consts::PI;
use yard::{Line, Yard};

/// Middle line of a corner, in metres.
const CORNER: f32 = 1.5;
/// Metres between an opening and the belt that belongs to it.
const REACH: f32 = 0.5;
/// Metres between the legs of a belt.
const LEGS: f32 = 3.0;

mod yard;

struct Library;

#[gdextension]
unsafe impl ExtensionLibrary for Library {}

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
    /// The names behind the numbers in the layout.
    goods: Vec<String>,
    /// Of each belt.
    legs: Vec<Vec<Leg>>,
    /// Of each shaft or pipe.
    rods: Vec<Vec<Rod>>,
    states: Vec<State>,
    yard: Yard,
    view: Option<FactoryView>,
    falling: Vec<Move>,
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
            // After a pause of the picture it goes on where it was, without racing to catch up.
            for _ in self.ticks..due.min(self.ticks + 4) {
                self.yard.tick(TICK as f32);
            }
            self.ticks = due;
            for (m, machine) in self.yard.machines.iter().enumerate() {
                if self.states[m] != machine.state() {
                    self.states[m] = machine.state();
                    view.set_machine(m as u32, self.states[m]);
                }
            }
            view.tick(due as f64 * TICK, &self.yard, sight);
        }
        let now = self.now;
        self.falling.retain(|m| {
            let (height, done) = m.height(now - m.start);
            view.raise(m.machine, height);
            !done
        });
        view.frame(self.now, &self.yard, sight);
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
    /// kit_glow (.png) from it. Forgets what was placed. Returns what went wrong, or nothing.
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
        let Some(kind) = self.layout.kinds.iter().position(|k| k.id == id) else {
            godot_error!("There is no model called {id}");
            return -1;
        };
        self.layout.machines.push(Machine { kind: kind as u16, at, turn });
        self.states.push(State::Running);
        self.yard.machines.push(yard::Machine::default());
        self.states.len() as i64 - 1
    }

    /// A belt or lift through these points, with legs to the ground and round corners. The surface
    /// lies on the points. `grounds` is the height of the ground at each point, if it isn't `ground`.
    #[func]
    fn belt(
        &mut self,
        points: PackedVector3Array,
        speed: f32,
        item: GString,
        goods_per_metre: f32,
        #[opt(default = &PackedFloat32Array::new())] grounds: PackedFloat32Array,
    ) -> i64 {
        // Two points in the same place have no direction between them.
        let mut path: Vec<Vector3> = points.to_vec();
        path.dedup_by(|a, b| (*a - *b).length() < 0.01);
        if path.len() < 2 || path.len() > u16::MAX as usize {
            godot_error!("A belt needs at least two different points");
            return -1;
        }
        let path = rounded(&path);
        let good = self.goods.iter().position(|g| *g == item.to_string()).unwrap_or_else(|| {
            godot_error!("There is no model called item_{item}");
            0
        });
        self.add_legs(&path, &points.to_vec(), &grounds.to_vec());
        let length = path.windows(2).map(|p| (p[1] - p[0]).length()).sum();
        self.yard.lines.push(Line::new(length, speed.max(0.0), good as u16, goods_per_metre.clamp(0.0, 10.0)));
        self.layout.add_belt(&path, speed.max(0.0), good as u16) as i64
    }

    /// A drive shaft between two points, with its supports. Returns its number.
    #[func]
    fn shaft(&mut self, from: Vector3, to: Vector3) -> i64 {
        // One model is 2 m long.
        let pieces = ((to - from).length() / 2.0).round().max(1.0);
        let step = (to - from) / pieces;
        let rod = |i| {
            let from = from + step * i as f32;
            Rod { kind: RodKind::Shaft, from, to: from + step }
        };
        self.rods.push((0..pieces as usize).map(rod).collect());
        self.rods.len() as i64 - 1
    }

    /// Returns its number, counted together with the shafts.
    #[func]
    fn pipe(&mut self, from: Vector3, to: Vector3) -> i64 {
        self.rods.push(vec![Rod { kind: RodKind::Pipe, from, to }]);
        self.rods.len() as i64 - 1
    }

    /// Takes a machine away at the next `build`. `lift` does it in sight.
    #[func]
    fn remove(&mut self, machine: i64) {
        if (machine as usize) < self.states.len() {
            self.layout.gone_machines.insert(machine as u32);
        }
    }

    /// Takes a belt away at the next `build`, with what lies on it.
    #[func]
    fn remove_belt(&mut self, belt: i64) {
        if let Some(legs) = self.legs.get_mut(belt as usize) {
            legs.clear();
            self.yard.lines[belt as usize].stop();
            self.layout.gone_belts.insert(belt as u32);
        }
    }

    /// Takes a shaft or pipe away at the next `build`.
    #[func]
    fn remove_shaft(&mut self, shaft: i64) {
        if let Some(rods) = self.rods.get_mut(shaft as usize) {
            rods.clear();
        }
    }

    /// Forgets everything that was placed, and starts counting from 0. The models stay.
    #[func]
    fn clear(&mut self) {
        let (kinds, goods) = (std::mem::take(&mut self.layout.kinds), std::mem::take(&mut self.layout.goods));
        self.layout = Layout { kinds, goods, ..Default::default() };
        self.yard = Yard::default();
        (self.states, self.legs, self.rods, self.falling) = Default::default();
        self.view = None;
    }

    /// Splitter, merger or corner.
    #[func]
    fn joint(&mut self, at: Vector3) {
        self.layout.joints.push(at);
    }

    /// Shows everything placed so far. Call it again after changes.
    #[func]
    fn build(&mut self) {
        self.connect();
        self.layout.legs = self.legs.concat();
        self.layout.rods = self.rods.concat();
        let layout = self.layout.clone();
        if let Some(view) = &mut self.view {
            view.lay(layout);
        } else {
            let Some(world) = self.base().get_world_3d() else {
                return godot_error!("Add the node to a scene before building");
            };
            let looks = self.looks();
            let ranges = Ranges {
                near: self.near,
                middle: self.middle,
                far: self.far,
                goods: self.middle * 1.15,
                ..Default::default()
            };
            let quality = Quality { ranges, lights: self.lights.max(0) as usize, ..Default::default() };
            self.view = Some(FactoryView::new(layout, looks, quality, world.get_scenario()));
        }
        let camera = self.base().get_viewport().and_then(|v| v.get_camera_3d());
        let belts: Vec<_> = (0..self.yard.lines.len()).map(|b| self.belt_state(b)).collect();
        let Some(view) = &mut self.view else { return };
        for (m, &s) in self.states.iter().enumerate() {
            view.set_machine(m as u32, s);
        }
        for (b, &s) in belts.iter().enumerate() {
            view.set_belt(b as u32, s);
        }
        if let Some(camera) = camera {
            view.arrive(camera.get_global_position());
        }
    }

    /// How long one piece of work takes, and how many goods it takes and gives per opening. Without
    /// this it is 2 seconds, one of each. Call it before `build`.
    #[func]
    fn work(&mut self, machine: i64, seconds: f32, takes: PackedInt32Array, gives: PackedInt32Array) {
        let Some(m) = self.yard.machines.get_mut(machine as usize) else {
            return godot_error!("There is no machine {machine}");
        };
        m.seconds = seconds;
        m.recipe = [takes, gives].map(|c| c.as_slice().iter().map(|&n| n.max(0) as u32).collect());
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
        // Running is what follows from its goods.
        self.yard.machines[machine as usize].forced = (state != State::Running).then_some(state);
        if let Some(view) = &mut self.view {
            view.set_machine(machine as u32, state);
        }
    }

    /// Lets a machine fall into place after `delay` seconds. Until then it hangs above it.
    /// It lands `delay` + 0.09 seconds from now. Call it after `build`.
    #[func]
    fn settle(&mut self, machine: i64, delay: f64) {
        self.start_move(machine, Some(delay.max(0.0)));
    }

    /// Lifts a machine and takes it away. Its number is not used again.
    #[func]
    fn lift(&mut self, machine: i64) {
        self.set_machine(machine, "no_power".into());
        self.start_move(machine, None);
        self.remove(machine);
    }

    #[func]
    fn set_belt(&mut self, belt: i64, moving: bool) {
        let Some(m) = self.yard.lines.get_mut(belt as usize) else {
            return godot_error!("There is no belt {belt}");
        };
        m.moving = moving;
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

/// A machine on its way down to its place, or up and away.
struct Move {
    machine: u32,
    start: f64,
    /// Seconds it hangs before it falls. `None`: it is taken away.
    hangs: Option<f64>,
}

impl Move {
    /// Metres above its place, or `None` when it is gone; and if this is the end.
    fn height(&self, since: f64) -> (Option<f32>, bool) {
        match self.hangs {
            Some(hangs) => {
                let part = ((since - hangs) / 0.09).clamp(0.0, 1.0) as f32;
                (Some(0.12 * (1.0 - part * part)), part >= 1.0)
            }
            None if since >= 0.12 => (None, true),
            None => (Some(0.10 * (since / 0.12).max(0.0) as f32), false),
        }
    }
}

/// The height of the ground below a belt, between the points where it is given.
fn ground_at(place: Vector3, points: &[Vector3], grounds: &[f32]) -> Option<f32> {
    if grounds.len() != points.len() {
        return None;
    }
    let stretch = |i: usize| {
        let (a, b) = (points[i], points[i + 1]);
        let part = ((place - a).dot(b - a) / (b - a).length_squared().max(1e-6)).clamp(0.0, 1.0);
        ((a.lerp(b, part) - place).length(), grounds[i] + (grounds[i + 1] - grounds[i]) * part)
    };
    (0..points.len().saturating_sub(1)).map(stretch).min_by(|a, b| a.0.total_cmp(&b.0)).map(|s| s.1)
}

impl FactoryDrawing {
    fn start_move(&mut self, machine: i64, hangs: Option<f64>) {
        if machine < 0 || machine as usize >= self.states.len() {
            return godot_error!("There is no machine {machine}");
        }
        let machine = machine as u32;
        self.falling.retain(|m| m.machine != machine);
        let new = Move { machine, start: self.now, hangs };
        if let Some(view) = &mut self.view {
            view.raise(machine, new.height(0.0).0);
        }
        self.falling.push(new);
    }

    fn looks(&self) -> Looks {
        let layout = &self.layout;
        let mut looks = Looks::simple(layout, Triangles([60; 4]));
        looks.kinds = layout.kinds.iter().filter_map(|k| self.models.get(&k.id).cloned()).collect();
        looks.use_kit(|name| self.models.get(name));
        let goods = self.goods.iter().filter_map(|g| self.models.get(&format!("item_{g}")));
        looks.goods = goods.map(|g| [g.levels[0].clone(), g.levels[1].clone()]).collect();
        if let [colour, normal, orm, glow] = &self.pictures[..] {
            let [colour, normal, orm, glow] = [colour, normal, orm, glow].map(|p| p.get_rid());
            looks.sheet = Some(Sheet { colour, normal, orm, glow });
        }
        looks
    }

    /// A leg every 3 m, wherever the belt hangs above the ground.
    fn add_legs(&mut self, path: &[Vector3], points: &[Vector3], grounds: &[f32]) {
        let mut legs = vec![];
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
                let ground = ground_at(foot, points, grounds).unwrap_or(self.ground);
                let height = foot.y - ground;
                if height > 0.4 {
                    let foot = Vector3::new(foot.x, ground, foot.z);
                    legs.push(Leg { foot, height, turn: along.x.atan2(along.z) });
                }
                next += LEGS;
            }
            next -= flat;
        }
        self.legs.push(legs);
    }

    /// Finds which belt ends or begins at which opening.
    fn connect(&mut self) {
        for l in &mut self.yard.lines {
            (l.from, l.to) = (None, None);
        }
        for (m, place) in self.layout.machines.iter().enumerate() {
            let Some(model) = self.models.get(&self.layout.kinds[place.kind as usize].id) else { continue };
            let machine = &mut self.yard.machines[m];
            machine.part(model.ways.into.len(), model.ways.out.len());
            if self.layout.gone_machines.contains(&(m as u32)) {
                continue;
            }
            let near =
                |port: Vector3, end: Vector3| (place.at + port.rotated(Vector3::UP, place.turn) - end).length() < REACH;
            for (b, line) in self.yard.lines.iter_mut().enumerate() {
                if self.layout.gone_belts.contains(&(b as u32)) {
                    continue;
                }
                let path = self.layout.path(b as u32);
                let (first, last) = (path[0], path[path.len() - 1]);
                if let Some(n) = model.ways.into.iter().position(|w: &Way| near(w.start(), last)) {
                    line.to = Some((m, n));
                    machine.join_in(n, line.good);
                }
                if let Some(n) = model.ways.out.iter().position(|w| near(w.end().0, first)) {
                    line.from = Some((m, n));
                    machine.join_out(n, line.good);
                    let (end, hot) = model.ways.out[n].end();
                    let drop = (place.at.y + end.y - first.y).max(0.0);
                    (self.layout.belts[b].drop, self.layout.belts[b].hot) = (drop, hot);
                }
            }
        }
    }

    fn belt_state(&self, belt: usize) -> BeltState {
        let line = &self.yard.lines[belt];
        BeltState { moving: line.moving, goods_per_metre: if line.from.is_none() { 1.0 / line.every } else { 0.7 } }
    }

    fn read_folder(&mut self, folder: &str) -> Result<(), String> {
        for file in DirAccess::get_files_at(folder).as_slice() {
            let file = file.to_string();
            let Some(name) = file.strip_suffix(".glb") else { continue };
            let bytes = FileAccess::get_file_as_bytes(&format!("{folder}/{file}"));
            let model = model::read(bytes.as_slice()).map_err(|e| format!("{file}: {e}"))?;
            self.models.insert(name.to_string(), model);
        }
        let id = |name: &String| !["item_", "belt_", "lift_", "shaft_"].iter().any(|p| name.starts_with(p));
        self.layout.kinds = self
            .models
            .iter()
            .filter(|m| id(m.0))
            .map(|(name, model)| Kind {
                id: name.clone(),
                size: model.size(),
                roof: Roof::Slate,
                chimneys: 0,
                turns: 0.25,
            })
            .collect();
        self.goods = self.models.keys().filter_map(|k| k.strip_prefix("item_")).map(String::from).collect();
        // The colour is for goods painted on far belts.
        let good = |i| Good { shape: i as u8, colour: Color::from_rgb(0.42, 0.33, 0.27) };
        self.layout.goods = (0..self.goods.len()).map(good).collect();
        self.clear();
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
    fn pieces_fall_faster_and_faster_and_then_lie_still() {
        let m = Move { machine: 0, start: 0.0, hangs: Some(0.5) };
        assert_eq!(m.height(0.4), (Some(0.12), false));
        assert!(m.height(0.545).0 > Some(0.08));
        assert_eq!(m.height(0.6), (Some(0.0), true));
        let away = Move { machine: 0, start: 0.0, hangs: None };
        assert!(!away.height(0.1).1);
        assert_eq!(away.height(0.13), (None, true));
    }

    #[test]
    fn slopes_keep_their_bend() {
        let v = Vector3::new;
        let path = [v(0., 1., 0.), v(0., 1., 5.), v(0., 4., 10.)];
        assert_eq!(rounded(&path), path);
    }
}
