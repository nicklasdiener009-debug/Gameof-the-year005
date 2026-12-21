//! The part of the benchmark that is not measured by hand: builds the factory and plays it.

mod factory;
mod standin;

use factory::{lay_out, Input, Spread};
use ff_factory_view::goods::Sight;
use ff_factory_view::grid::Ranges;
use ff_factory_view::layout::Layout;
use ff_factory_view::looks::{Looks, Sheet};
use ff_factory_view::model::{self, Model};
use ff_factory_view::parts::Triangles;
use ff_factory_view::view::{FactoryView, Quality, TICK};
use godot::classes::Camera3D;
use godot::prelude::*;
use standin::StandIn;
use std::collections::HashMap;
use std::f32::consts::PI;

struct Bench;

#[gdextension]
unsafe impl ExtensionLibrary for Bench {}

#[derive(GodotClass)]
#[class(init, base = Node3D)]
struct FactoryBench {
    base: Base<Node3D>,
    input: Option<Input>,
    playing: Option<(FactoryView, StandIn)>,
    now: f64,
    ticks: u64,
    models: HashMap<String, Model>,
    sheet: Option<Sheet>,
}

impl FactoryBench {
    /// Until there are more models, every machine is a smelting hearth of its own size.
    fn dress(&self, looks: &mut Looks, layout: &Layout) {
        looks.sheet = self.sheet;
        if let Some(hearth) = self.models.get("hearth") {
            for (look, kind) in looks.kinds.iter_mut().zip(&layout.kinds) {
                let size = (kind.size.x / 6.0).min(kind.size.z / 5.0);
                *look = hearth.placed(Basis::IDENTITY, size, Vector3::ZERO);
                // The first hearth has no mark for its light yet.
                if look.lights.is_empty() {
                    look.lights.push(Vector3::new(0.0, 1.3, 2.2) * size);
                }
            }
        }
        looks.use_kit(|name| self.models.get(name));
        for shape in 0..looks.goods.len() {
            if let Some(m) = self.models.get(["item_iron_ore", "item_iron_bar"][shape % 2]) {
                looks.use_good(shape, m);
            }
        }
    }
}

#[godot_api]
impl FactoryBench {
    /// Reads the test factory. Returns what went wrong, or nothing.
    #[func]
    fn read(&mut self, json: GString) -> GString {
        match serde_json::from_str(&json.to_string()) {
            Ok(input) => {
                self.input = Some(input);
                GString::new()
            }
            Err(e) => GString::from(e.to_string().as_str()),
        }
    }

    /// A finished model, or what is wrong with it.
    #[func]
    fn add_model(&mut self, name: GString, glb: PackedByteArray) -> GString {
        match model::read(glb.as_slice()) {
            Ok(m) => {
                self.models.insert(name.to_string(), m);
                GString::new()
            }
            Err(e) => GString::from(e.as_str()),
        }
    }

    #[func]
    fn set_sheet(&mut self, colour: Rid, normal: Rid, orm: Rid, glow: Rid) {
        self.sheet = Some(Sheet { colour, normal, orm, glow });
    }

    /// Builds a scene. Options: spread (site, all or belts), near, middle, far, end, goods, goods_detailed, triangles, shadows, smoke, lights,
    /// models (finished models instead of simple shapes).
    #[func]
    fn start(&mut self, options: VarDictionary) -> VarDictionary {
        self.playing = None;
        let Some(input) = &self.input else { return VarDictionary::new() };
        let number = |name: &str, or: f32| options.get(name).map_or(or, |v| v.to::<f64>() as f32);
        let flag = |name: &str, or: bool| options.get(name).map_or(or, |v| v.to::<bool>());
        let r = Ranges::default();
        let mut quality = Quality {
            ranges: Ranges {
                near: number("near", r.near),
                middle: number("middle", r.middle),
                far: number("far", r.far),
                end: number("end", r.end),
                goods: number("goods", r.goods),
                goods_detailed: number("goods_detailed", r.goods_detailed),
            },
            smoke: flag("smoke", true),
            shadows: flag("shadows", true),
            ..Default::default()
        };
        quality.lights = number("lights", 32.0) as usize;
        let spread = match options.get("spread").map(|s| s.to::<GString>().to_string()).as_deref() {
            Some("all") => Spread::AllInOnePlace,
            Some("belts") => Spread::OnlyBelts,
            _ => Spread::OneSite,
        };
        let f = lay_out(input, spread);
        let mut facts = VarDictionary::new();
        facts.set("machines", f.layout.machines.len() as i64);
        facts.set("belts", f.layout.belts.len() as i64);
        facts.set("joints", f.layout.joints.len() as i64);
        facts.set("rods", f.layout.rods.len() as i64);
        facts.set("middle", f.middle);
        facts.set("busiest", f.busiest);
        let mut standin = StandIn::new(&f.layout, f.density, f.belts_of_machine, f.gap);
        facts.set("goods", standin.count() as i64);
        let Some(world) = self.base().get_world_3d() else { return facts };
        let triangles = options.get("triangles").map_or(Triangles::default(), |t| {
            let t = t.to::<PackedInt32Array>();
            Triangles([0, 1, 2, 3].map(|i| t[i] as usize))
        });
        let mut looks = Looks::simple(&f.layout, triangles);
        if flag("models", false) {
            self.dress(&mut looks, &f.layout);
        }
        let mut view = FactoryView::new(f.layout, looks, quality, world.get_scenario());
        standin.begin(&mut view);
        self.playing = Some((view, standin));
        (self.now, self.ticks) = (0.0, 0);
        facts
    }

    #[func]
    fn arrive(&mut self, eye: Vector3) {
        if let Some((view, _)) = &mut self.playing {
            view.arrive(eye);
        }
    }

    /// Plays on by `delta` seconds, seen from `camera`.
    #[func]
    fn play(&mut self, delta: f64, camera: Gd<Camera3D>) {
        let Some((view, standin)) = &mut self.playing else { return };
        let place = camera.get_camera_transform();
        // The cone around the picture's corners, and 15 degrees more for turns between two ticks.
        let size = camera.get_viewport().map_or(Vector2::ONE, |v| v.get_visible_rect().size);
        let up = (camera.get_fov() / 360.0 * PI).tan();
        let half_angle = (up * (1.0_f32 + (size.x / size.y).powi(2)).sqrt()).atan() + PI / 12.0;
        let sight = Sight { eye: place.origin, ahead: -place.basis.col_c(), half_angle };
        self.now += delta;
        let due = (self.now / TICK) as u64;
        if due > self.ticks {
            // After a hitch the game skips the pictures in between, not the time.
            self.ticks = due;
            let now = due as f64 * TICK;
            standin.tick(view, now);
            view.tick(now, standin, sight);
        }
        view.frame(self.now, standin, sight);
    }

    #[func]
    fn stats(&self) -> VarDictionary {
        let mut d = VarDictionary::new();
        if let Some((view, _)) = &self.playing {
            let s = view.stats();
            d.set("groups", s.draw_groups as i64);
            d.set("goods", s.goods as i64);
            for (name, n) in [
                ("machine_triangles", s.machine_triangles),
                ("belt_triangles", s.belt_triangles),
                ("other_triangles", s.other_triangles),
                ("good_triangles", s.good_triangles),
            ] {
                d.set(name, n as i64);
            }
            d.set("lights", s.lights as i64);
            d.set("waiting", s.squares_waiting as i64);
            d.set("frame_us", s.frame_us as i64);
            d.set("tick_us", s.tick_us as i64);
            d.set("sent", s.sent as i64);
            d.set("ticks", self.ticks as i64);
        }
        d
    }

    #[func]
    fn stop(&mut self) {
        self.playing = None;
    }
}
