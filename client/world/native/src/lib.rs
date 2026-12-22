//! Draws a map pack in Godot. The simulation never uses this code.
//!
//! The whole height map sits in one texture. A few hundred square patches of the same mesh
//! read it in the vertex shader, small ones near the eye and large ones far away, so moving
//! never builds a mesh. Trees and rocks near the eye are put up tile by tile, a few a frame.
//!
//! Godot has z to the south, the simulation to the north: `south = -z`.

mod patches;
mod shapes;
mod textures;
mod things;

use ff_terrain::{Kind, Land, Pack};
use godot::classes::{Image, Material, RenderingServer};
use godot::prelude::*;
use std::sync::mpsc::{channel, Receiver};

struct Extension;

#[gdextension]
unsafe impl ExtensionLibrary for Extension {}

struct Loaded {
    pack: Pack,
    pictures: textures::Pictures,
    limits: patches::Limits,
    read_ms: u64,
}

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct LandView {
    loading: Option<Receiver<Result<Box<Loaded>, String>>>,
    loaded: Option<Box<Loaded>>,
    patches: Option<patches::Patches>,
    things: Option<things::Things>,
    fault: GString,
}

#[godot_api]
impl LandView {
    /// Starts reading a map pack on another thread, from the bytes of its file. Ask `ready` each frame.
    /// `colours` has one entry for each kind of ground, in the order of the pack.
    #[func]
    fn open(&mut self, pack: PackedByteArray, colours: PackedColorArray) {
        let (send, receive) = channel();
        let pack = pack.to_vec();
        let colours: Vec<[f32; 3]> = colours.as_slice().iter().map(|c| [c.r, c.g, c.b]).collect();
        self.loading = Some(receive);
        std::thread::spawn(move || {
            // The view may be gone by the time this is done; then nobody wants the answer.
            let _ = send.send(load(&pack, &colours));
        });
    }

    /// True once, when everything is read. `fault` says what went wrong, if something did.
    #[func]
    fn ready(&mut self) -> bool {
        let Some(answer) = self.loading.as_ref().and_then(|l| l.try_recv().ok()) else { return false };
        self.loading = None;
        match answer {
            Ok(loaded) => self.loaded = Some(loaded),
            Err(e) => self.fault = GString::from(e.as_str()),
        }
        self.loaded.is_some()
    }

    #[func]
    fn fault(&self) -> GString {
        self.fault.clone()
    }

    #[func]
    fn read_ms(&self) -> i64 {
        self.loaded.as_ref().map_or(0, |l| l.read_ms as i64)
    }

    /// Hands over a picture for the shaders, once: heights, normals, ground, colours or water.
    #[func]
    fn picture(&mut self, name: GString) -> Option<Gd<Image>> {
        self.loaded.as_mut()?.pictures.take(&name.to_string())
    }

    /// What the land shader needs to find its way in the pictures.
    #[func]
    fn measures(&self) -> VarDictionary {
        let mut d = VarDictionary::new();
        if let Some(land) = self.land() {
            d.set("points", land.points() as i64);
            d.set("corner", land.corner_mm() as f32 / 1000.0);
            d.set("base", land.base_cm() as f32 / 100.0);
            d.set("range", patches::RANGE);
        }
        d
    }

    /// Puts up the land and its water in a world. Call after `ready`.
    #[func]
    fn show_land(&mut self, scenario: Rid, land: Gd<Material>, water: Gd<Material>) {
        if let Some(l) = &self.loaded {
            self.patches = Some(patches::Patches::new(&l.pack.land, &l.limits, scenario, land, water));
        }
    }

    /// Puts up trees, rocks and ore places.
    #[func]
    fn show_things(&mut self, scenario: Rid, material: Gd<Material>) {
        if let Some(l) = &self.loaded {
            self.things = Some(things::Things::new(&l.pack, scenario, material));
        }
    }

    /// The mesh of a small stone, for the shader that strews them.
    #[func]
    fn small_stone(&self) -> VarArray {
        shapes::pebble().arrays()
    }

    /// The mesh of a bush, for the same shader.
    #[func]
    fn bush(&self) -> VarArray {
        shapes::bush().arrays()
    }

    /// Follows the eye. Call every frame. Returns how many tiles still wait to be put up.
    #[func]
    fn follow(&mut self, eye: Vector3, tiles_per_frame: i64) -> i64 {
        let Some(l) = &self.loaded else { return 0 };
        let mut waiting = 0;
        if let Some(p) = &mut self.patches {
            p.follow(eye);
        }
        if let Some(t) = &mut self.things {
            waiting = t.follow(&l.pack.land, eye, tiles_per_frame.max(1) as usize);
        }
        waiting as i64
    }

    /// Height of the land in metres, the same surface the simulation walks on.
    #[func]
    fn height_at(&self, x: f64, south: f64) -> f64 {
        self.land().map_or(0.0, |l| f64::from(l.height(mm(x), mm(-south))) / 1000.0)
    }

    /// Height of the water in metres, or -INF where the land is dry.
    #[func]
    fn water_at(&self, x: f64, south: f64) -> f64 {
        let water = self.land().and_then(|l| l.water(mm(x), mm(-south)));
        water.map_or(f64::NEG_INFINITY, |w| f64::from(w) / 1000.0)
    }

    /// Kind of ground, by its place in the list of colours.
    #[func]
    fn ground_at(&self, x: f64, south: f64) -> i64 {
        self.land().map_or(0, |l| l.ground(mm(x), mm(-south)) as i64)
    }

    #[func]
    fn roads(&self) -> Array<PackedVector2Array> {
        let roads = self.loaded.iter().flat_map(|l| &l.pack.roads);
        roads.map(|r| r.iter().map(|&(x, z)| Vector2::new(x as f32 / 1e3, z as f32 / -1e3)).collect()).collect()
    }

    /// Places as (kind, position): sites, town, visitor gates, raid camps, things to discover.
    #[func]
    fn places(&self) -> VarArray {
        let mut out = VarArray::new();
        let Some(l) = &self.loaded else { return out };
        let sites = l.pack.sites.iter().map(|s| (format!("site_{}", l.pack.site_kinds[usize::from(s.kind)]), s.x, s.z));
        for (kind, x, z) in sites.chain(l.pack.places.iter().map(|p| (p.kind.clone(), p.x, p.z))) {
            let at = Vector3::new(x as f32 / 1e3, l.pack.land.height(x, z) as f32 / 1e3, z as f32 / -1e3);
            out.push(&varray![kind.as_str(), at].to_variant());
        }
        out
    }

    /// What is up right now, for measuring.
    #[func]
    fn numbers(&self) -> VarDictionary {
        let mut d = VarDictionary::new();
        d.set("patches", self.patches.as_ref().map_or(0, |p| p.shown()) as i64);
        d.set("tiles", self.things.as_ref().map_or(0, |t| t.tiles_up()) as i64);
        d
    }

    fn land(&self) -> Option<&Land> {
        self.loaded.as_ref().map(|l| &l.pack.land)
    }
}

fn mm(metres: f64) -> i32 {
    (metres * 1000.0).round() as i32
}

fn load(bytes: &[u8], colours: &[[f32; 3]]) -> Result<Box<Loaded>, String> {
    let start = std::time::Instant::now();
    if colours.len() != Kind::ALL.len() {
        return Err(format!("{} colours for {} kinds of ground", colours.len(), Kind::ALL.len()));
    }
    let pack = Pack::read(bytes).map_err(|e| format!("the map: {e}"))?;
    let pictures = textures::Pictures::of(&pack, colours);
    let limits = patches::Limits::of(&pack.land);
    Ok(Box::new(Loaded { pack, pictures, limits, read_ms: start.elapsed().as_millis() as u64 }))
}

/// Something in the RenderingServer that has to be given back.
struct Owned(Rid);

impl Drop for Owned {
    fn drop(&mut self) {
        RenderingServer::singleton().free_rid(self.0);
    }
}
