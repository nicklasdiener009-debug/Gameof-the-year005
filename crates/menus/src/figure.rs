//! The player as they look and what they wear: layers made by `assets/source/models/fine/figure_pictures.py`,
//! the skin and the cloth in the colours of `ff_api::Look`.

use crate::look::{read_png, rgb};
use egui::{pos2, vec2, Color32, Context, Painter, Rect, TextureHandle, TextureOptions, Vec2};
use serde_json::Value;
use std::cell::RefCell;
use std::collections::BTreeMap;

/// The colours to choose from, in the order of `ff_api::Look`. `FFPeople` in the engine paints
/// with the same ones; the first of each list is the model as it was painted.
pub const SKIN: [u32; 5] = [0xC08A68, 0xD9A98A, 0xA8704C, 0x7E4F35, 0x57372A];
pub const DYE: [u32; 6] = [0x8A7A5C, 0x6E2A22, 0x2E4A63, 0x3F5A34, 0x8C6A24, 0x4A3550];

macro_rules! layers {
    ($($name:literal)*) => { [$(($name, include_bytes!(concat!("../art/figure/", $name, ".png")) as &[u8])),*] };
}
const LAYERS: [(&str, &[u8]); 13] = layers!["whole" "skin" "cloth" "cap" "padded_head" "padded_body" "padded_limbs"
    "riveted_head" "riveted_body" "riveted_limbs" "plate_head" "plate_body" "plate_limbs"];
const MAKES: [&str; 4] = ["", "padded", "riveted", "plate"];

struct Layer {
    at: Vec2,
    size: Vec2,
    /// How light it was painted, for the two that get a colour.
    tone: [f32; 3],
    /// Read when it is first seen, at full and at half size.
    sizes: RefCell<Option<[TextureHandle; 2]>>,
}

pub struct Figure {
    size: Vec2,
    layers: BTreeMap<&'static str, Layer>,
}

impl Default for Figure {
    fn default() -> Self {
        let told: Value = serde_json::from_str(include_str!("../art/figure/figure.json")).expect("our own file");
        let n = |v: &Value| v.as_f64().unwrap_or(1.0) as f32;
        let two = |v: &Value| vec2(n(&v[0]), n(&v[1]));
        let layer = |name: &str| {
            let of = &told["layers"][name];
            let tone = std::array::from_fn(|i| n(&of["tone"][i]));
            Layer { at: two(&of["at"]), size: two(&of["size"]), tone, sizes: RefCell::default() }
        };
        Self { size: two(&told["size"]), layers: LAYERS.iter().map(|(name, _)| (*name, layer(name))).collect() }
    }
}

impl Figure {
    /// Where the figure stands in this room.
    pub fn place(&self, room: Rect) -> Rect {
        let grow = (room.width() / self.size.x).min(room.height() / self.size.y);
        Rect::from_center_size(room.center(), self.size * grow)
    }

    /// `look` as in `ff_api::Look`, `worn` the makes on head, body and limbs. `seen` below 1 is a shadow of it.
    pub fn paint(&self, p: &Painter, on: Rect, look: [u8; 3], worn: [u64; 3], seen: f32) {
        let mut p = p.clone();
        p.multiply_opacity(seen);
        let p = &p;
        self.layer(p, on, "whole", Color32::WHITE);
        self.layer(p, on, "skin", self.tint("skin", &SKIN, look[0]));
        self.layer(p, on, "cloth", self.tint("cloth", &DYE, look[2]));
        if worn[0] == 0 && look[1] == 0 {
            self.layer(p, on, "cap", Color32::WHITE);
        }
        for (part, name) in [(2, "limbs"), (1, "body"), (0, "head")] {
            let make = MAKES.get(worn[part] as usize).copied().unwrap_or_default();
            if !make.is_empty() {
                self.layer(p, on, &format!("{make}_{name}"), Color32::WHITE);
            }
        }
    }

    fn tint(&self, name: &str, colours: &[u32], chosen: u8) -> Color32 {
        let of = |hex: u32| rgb(hex).to_array().map(f32::from);
        let (painted, now) = (of(colours[0]), of(colours.get(usize::from(chosen)).copied().unwrap_or(colours[0])));
        let tone = self.layers[name].tone;
        let [r, g, b] = std::array::from_fn(|i| (now[i] / painted[i] * tone[i] * 255.0).round().min(255.0) as u8);
        Color32::from_rgb(r, g, b)
    }

    fn layer(&self, p: &Painter, on: Rect, name: &str, tint: Color32) {
        let Some(layer) = self.layers.get(name) else { return };
        let mut sizes = layer.sizes.borrow_mut();
        let sizes = sizes.get_or_insert_with(|| load(p.ctx(), name));
        let grow = on.width() / self.size.x;
        let small = usize::from(grow * p.ctx().pixels_per_point() < 0.62);
        let place = Rect::from_min_size(on.min + layer.at * grow, layer.size * grow);
        p.image(sizes[small].id(), place, Rect::from_min_max(pos2(0.0, 0.0), pos2(1.0, 1.0)), tint);
    }
}

fn load(ctx: &Context, name: &str) -> [TextureHandle; 2] {
    let bytes = LAYERS.iter().find(|(n, _)| *n == name).map(|(_, bytes)| *bytes).expect("a layer of the figure");
    let full = read_png(bytes);
    let half = crate::look::halved(&full);
    let load = |size: &str, p| ctx.load_texture(format!("figure {name} {size}"), p, TextureOptions::LINEAR);
    [load("full", full), load("half", half)]
}
