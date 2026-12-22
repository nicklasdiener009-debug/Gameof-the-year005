//! Colours, letters and the painted pieces of all screens: a master builder's book by the
//! light of the forge. Dark oak and brass outside, dark pages inside; what is chosen glows
//! like hot metal. Sizes are in points; a window is always 720 points high.

use egui::epaint::text::{FontData, FontDefinitions};
use egui::{
    pos2, vec2, Color32, ColorImage, Context, FontFamily, FontId, Mesh, Painter, Pos2, Rect, TextureHandle,
    TextureOptions, Vec2,
};
use serde_json::Value;
use std::collections::BTreeMap;

pub const fn rgb(hex: u32) -> Color32 {
    Color32::from_rgb((hex >> 16) as u8, (hex >> 8) as u8, hex as u8)
}

pub const TEXT: Color32 = rgb(0xF1E4C9);
pub const SOFT: Color32 = rgb(0xBBA88A);
/// Headlines.
pub const HEAD: Color32 = rgb(0xE2C08A);
/// What the player can act on, and nothing else.
pub const GOLD: Color32 = rgb(0xF0B85A);
pub const EMBER: Color32 = rgb(0xFF9440);
/// Text on gold.
pub const COAL: Color32 = rgb(0x24160B);
/// Meanings. Never the only sign: a word, a number or an icon always says the same.
pub const GOOD: Color32 = rgb(0x9CCB74);
pub const BAD: Color32 = rgb(0xFF7D5E);
pub const CALM: Color32 = rgb(0x86B8D8);

/// Smallest text that stays readable on a 1280 x 720 window and on a MacBook.
pub const SMALL: f32 = 15.0;
pub const BODY: f32 = 17.0;
pub const BIG: f32 = 21.0;
pub const TITLE: f32 = 32.0;

/// Points across one piece of the page.
const PAGE: f32 = 256.0;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Weight {
    Regular,
    Medium,
    Bold,
    Title,
}

impl Weight {
    fn family(self) -> FontFamily {
        FontFamily::Name(
            match self {
                Self::Regular => "regular",
                Self::Medium => "medium",
                Self::Bold => "bold",
                Self::Title => "title",
            }
            .into(),
        )
    }

    pub fn font(self, size: f32) -> FontId {
        FontId::new(size, self.family())
    }
}

struct Piece {
    /// On the sheet, in pixels.
    at: Rect,
    cut: f32,
}

/// The painted pieces and the icons.
pub struct Look {
    skin: TextureHandle,
    pieces: BTreeMap<String, Piece>,
    page: TextureHandle,
    /// The same icons at full, half and quarter size, so that small ones stay smooth.
    icons: Vec<TextureHandle>,
    cells: Vec2,
    cell_of: BTreeMap<String, Vec2>,
    /// The open screen has the new look, see `fine.rs`.
    pub fine: std::cell::Cell<bool>,
}

impl Look {
    pub fn new(ctx: &Context) -> Self {
        letters(ctx);
        let skin = read_png(include_bytes!("../art/skin.png"));
        let icons = read_png(include_bytes!("../art/icons.png"));
        let half = halved(&icons);
        let quarter = halved(&half);
        let places: Value = serde_json::from_str(include_str!("../art/skin.json")).expect("made by make_skin.py");
        let cells: Value = serde_json::from_str(include_str!("../art/icons.json")).expect("made by make_icons.py");
        let n = |v: &Value| v.as_f64().unwrap_or(0.0) as f32;
        let pieces = places.as_object().into_iter().flatten().map(|(name, p)| {
            let at = Rect::from_min_size(pos2(n(&p["at"][0]), n(&p["at"][1])), vec2(n(&p["at"][2]), n(&p["at"][3])));
            (name.clone(), Piece { at, cut: n(&p["cut"]) })
        });
        let cell = n(&cells["cell"]);
        let size = vec2(icons.resolution()[0] as f32, icons.resolution()[1] as f32);
        let cell_of =
            cells["at"].as_object().into_iter().flatten().map(|(k, at)| (k.clone(), vec2(n(&at[0]), n(&at[1]))));
        let load = |name: &str, picture: ColorImage| ctx.load_texture(name, picture, TextureOptions::LINEAR);
        Self {
            pieces: pieces.collect(),
            cell_of: cell_of.collect(),
            cells: size / cell,
            fine: Default::default(),
            page: load("page", read_png(include_bytes!("../art/page.png"))),
            skin: load("skin", skin),
            icons: [icons, half, quarter]
                .into_iter()
                .enumerate()
                .map(|(i, p)| load(&format!("icons {i}"), p))
                .collect(),
        }
    }

    pub fn has_icon(&self, key: &str) -> bool {
        self.cell_of.contains_key(key)
    }

    /// A piece stretched over `on`; its rim keeps its size. The shadow and the glow lie
    /// inside of the piece, so `on` is a little larger than what is seen.
    pub fn plate(&self, p: &Painter, name: &str, on: Rect) {
        self.tinted(p, name, on, Color32::WHITE);
    }

    pub fn tinted(&self, p: &Painter, name: &str, on: Rect, tint: Color32) {
        if self.fine.get() && crate::fine::plate(p, name, on) {
            return;
        }
        let Some(piece) = self.pieces.get(name) else { return };
        let sheet = self.skin.resolution_vec2();
        let mut mesh = Mesh::with_texture(self.skin.id());
        // Two pixels of the sheet for each point.
        let rim = (piece.cut / 2.0).min(on.width() / 2.0).min(on.height() / 2.0);
        let (cut, steps) = if piece.cut > 0.0 { (piece.cut, 3) } else { (0.0, 1) };
        let to = |low: f32, high: f32, i: usize| [low, low + rim, high - rim, high][if steps == 1 { i * 3 } else { i }];
        let from =
            |low: f32, high: f32, i: usize| [low, low + cut, high - cut, high][if steps == 1 { i * 3 } else { i }];
        for y in 0..steps {
            for x in 0..steps {
                let there = Rect::from_min_max(
                    pos2(to(on.left(), on.right(), x), to(on.top(), on.bottom(), y)),
                    pos2(to(on.left(), on.right(), x + 1), to(on.top(), on.bottom(), y + 1)),
                );
                let a = pos2(from(piece.at.left(), piece.at.right(), x), from(piece.at.top(), piece.at.bottom(), y));
                let b = pos2(
                    from(piece.at.left(), piece.at.right(), x + 1),
                    from(piece.at.top(), piece.at.bottom(), y + 1),
                );
                let uv = Rect::from_min_max(pos2(a.x / sheet.x, a.y / sheet.y), pos2(b.x / sheet.x, b.y / sheet.y));
                mesh.add_rect_with_uv(there, uv, tint);
            }
        }
        p.add(mesh);
    }

    /// The dark page under everything in a window.
    pub fn page(&self, p: &Painter, on: Rect) {
        let mut mesh = Mesh::with_texture(self.page.id());
        let mut y = on.top();
        while y < on.bottom() {
            let mut x = on.left();
            while x < on.right() {
                let size = vec2(PAGE.min(on.right() - x), PAGE.min(on.bottom() - y));
                let uv = Rect::from_min_size(Pos2::ZERO, size / PAGE);
                mesh.add_rect_with_uv(Rect::from_min_size(pos2(x, y), size), uv, Color32::WHITE);
                x += PAGE;
            }
            y += PAGE;
        }
        p.add(mesh);
    }

    /// Soft light around a point.
    pub fn glow(&self, p: &Painter, middle: Pos2, radius: f32, colour: Color32) {
        if self.fine.get() {
            return;
        }
        self.tinted(p, "glow", Rect::from_center_size(middle, Vec2::splat(radius * 2.0)), colour);
    }

    pub fn icon(&self, p: &Painter, key: &str, on: Rect, tint: Color32) {
        let Some(cell) = self.cell_of.get(key) else { return };
        let pixels = on.width() * p.ctx().pixels_per_point();
        let sheet = &self.icons[if pixels > 60.0 {
            0
        } else if pixels > 30.0 {
            1
        } else {
            2
        }];
        // Half a pixel in from the edge, so that neighbours don't shine through.
        let inset = 0.5 / (sheet.resolution_vec2().x / self.cells.x);
        let uv = Rect::from_min_max(
            pos2((cell.x + inset) / self.cells.x, (cell.y + inset) / self.cells.y),
            pos2((cell.x + 1.0 - inset) / self.cells.x, (cell.y + 1.0 - inset) / self.cells.y),
        );
        p.image(sheet.id(), on, uv, tint);
    }
}

fn letters(ctx: &Context) {
    let fonts: [(&str, &'static [u8]); 4] = [
        ("regular", include_bytes!("../art/text-regular.ttf")),
        ("medium", include_bytes!("../art/text-medium.ttf")),
        ("bold", include_bytes!("../art/text-bold.ttf")),
        ("title", include_bytes!("../art/title.ttf")),
    ];
    let mut all = FontDefinitions::empty();
    for (name, bytes) in fonts {
        all.font_data.insert(name.to_owned(), FontData::from_static(bytes).into());
        all.families.insert(FontFamily::Name(name.into()), vec![name.to_owned()]);
    }
    for family in [FontFamily::Proportional, FontFamily::Monospace] {
        all.families.insert(family, vec!["regular".to_owned()]);
    }
    ctx.set_fonts(all);
}

fn read_png(bytes: &[u8]) -> ColorImage {
    let mut reader = png::Decoder::new(std::io::Cursor::new(bytes)).read_info().expect("our own picture");
    let mut out = vec![0; reader.output_buffer_size().expect("our own picture")];
    let info = reader.next_frame(&mut out).expect("our own picture");
    let size = [info.width as usize, info.height as usize];
    if info.color_type == png::ColorType::Rgb {
        ColorImage::from_rgb(size, &out[..info.buffer_size()])
    } else {
        ColorImage::from_rgba_unmultiplied(size, &out[..info.buffer_size()])
    }
}

fn halved(p: &ColorImage) -> ColorImage {
    let size = [p.resolution()[0] / 2, p.resolution()[1] / 2];
    let at = |x: usize, y: usize| p.pixels()[y * p.resolution()[0] + x].to_array();
    let mut pixels = Vec::with_capacity(size[0] * size[1]);
    for y in 0..size[1] {
        for x in 0..size[0] {
            let four = [at(2 * x, 2 * y), at(2 * x + 1, 2 * y), at(2 * x, 2 * y + 1), at(2 * x + 1, 2 * y + 1)];
            let mean = |c: usize| (four.iter().map(|p| u32::from(p[c])).sum::<u32>() / 4) as u8;
            pixels.push(Color32::from_rgba_premultiplied(mean(0), mean(1), mean(2), mean(3)));
        }
    }
    ColorImage::new(size, pixels)
}
