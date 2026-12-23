//! Colours, letters and pictures of all screens. `fine.rs` draws what they stand on. Sizes are in
//! points; a window is always 720 points high.

use crate::figure::Figure;
use egui::epaint::text::{FontData, FontDefinitions};
use egui::{
    pos2, vec2, Color32, ColorImage, Context, FontFamily, FontId, Painter, Rect, TextureHandle, TextureOptions, Vec2,
};
use serde_json::Value;
use std::cell::OnceCell;
use std::collections::BTreeMap;

pub const fn rgb(hex: u32) -> Color32 {
    Color32::from_rgb((hex >> 16) as u8, (hex >> 8) as u8, hex as u8)
}

pub const TEXT: Color32 = rgb(0xEFE6D3);
pub const SOFT: Color32 = rgb(0xA99C84);
/// Headlines.
pub const HEAD: Color32 = rgb(0xE6C98F);
/// What the player can act on, and nothing else.
pub const GOLD: Color32 = rgb(0xF2A93B);
pub const EMBER: Color32 = rgb(0xFF9440);
/// Text on gold.
pub const COAL: Color32 = rgb(0x221707);
/// Meanings. Never the only sign: a word, a number or an icon always says the same.
pub const GOOD: Color32 = rgb(0x9CCB74);
pub const BAD: Color32 = rgb(0xF08A70);
pub const CALM: Color32 = rgb(0x86B8D8);

/// Smallest text that stays readable on a 1280 x 720 window and on a MacBook.
pub const SMALL: f32 = 15.0;
pub const BODY: f32 = 17.0;
pub const BIG: f32 = 21.0;
pub const TITLE: f32 = 32.0;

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

/// Pictures of the models by content id, from `art/models`.
const MODELS: &[(&str, &[u8])] = include!(concat!(env!("OUT_DIR"), "/models.rs"));
const MODEL: usize = 256;
/// So many beside and below each other on one sheet: 2048 pixels, which every graphics card takes.
const SHEET: usize = 8;

/// The pictures, and the pieces of `fine.rs` by their names.
pub struct Look {
    icons: Sheet,
    /// Pictures of the finished models.
    models: Vec<Models>,
    pub figure: Figure,
}

/// Pictures of models on one sheet, read when the first of them is seen.
struct Models {
    files: &'static [(&'static str, &'static [u8])],
    sheet: OnceCell<Sheet>,
}

impl Look {
    pub fn new(ctx: &Context) -> Self {
        letters(ctx);
        let icons = read_png(include_bytes!("../art/icons.png"));
        let cells: Value = serde_json::from_str(include_str!("../art/icons.json")).expect("made by make_icons.py");
        let n = |v: &Value| v.as_f64().unwrap_or(0.0) as f32;
        let cell = n(&cells["cell"]);
        let cell_of =
            cells["at"].as_object().into_iter().flatten().map(|(k, at)| (k.clone(), vec2(n(&at[0]), n(&at[1]))));
        Self {
            icons: Sheet::new(ctx, "icons", icons, cell, cell_of.collect()),
            models: MODELS.chunks(SHEET * SHEET).map(|files| Models { files, sheet: OnceCell::new() }).collect(),
            figure: Figure::default(),
        }
    }

    pub fn has_icon(&self, key: &str) -> bool {
        self.icons.at.contains_key(key)
    }

    /// A piece of the look, a little smaller than `on`.
    pub fn plate(&self, p: &Painter, name: &str, on: Rect) {
        crate::fine::plate(p, name, on);
    }

    pub fn icon(&self, p: &Painter, key: &str, on: Rect, tint: Color32) {
        let sign = key.strip_prefix("ui.");
        if !sign.is_some_and(|name| crate::fine::sign(p, name, on, tint)) {
            match self.model(key) {
                Some(m) => m.sheet.get_or_init(|| Sheet::of_files(p.ctx(), "models", m.files, MODEL)),
                None => &self.icons,
            }
            .paint(p, key, on, tint);
        }
    }

    /// Whether there is a picture of the real thing.
    pub fn has_model(&self, key: &str) -> bool {
        self.model(key).is_some()
    }

    fn model(&self, key: &str) -> Option<&Models> {
        // `build.rs` sorts them.
        let n = MODELS.binary_search_by_key(&key, |(k, _)| k).ok()?;
        self.models.get(n / (SHEET * SHEET))
    }
}

/// Pictures side by side in cells of one size, at full, half and quarter size, so that small ones
/// stay smooth.
struct Sheet {
    sizes: Vec<TextureHandle>,
    /// How many cells lie beside and below each other.
    cells: Vec2,
    cell: f32,
    at: BTreeMap<String, Vec2>,
}

impl Sheet {
    fn new(ctx: &Context, name: &str, full: ColorImage, cell: f32, at: BTreeMap<String, Vec2>) -> Self {
        let cells = vec2(full.resolution()[0] as f32, full.resolution()[1] as f32) / cell;
        let half = halved(&full);
        let quarter = halved(&half);
        let all = [full, half, quarter].into_iter().enumerate();
        let sizes = all.map(|(i, p)| ctx.load_texture(format!("{name} {i}"), p, TextureOptions::LINEAR)).collect();
        Self { sizes, cells, cell, at }
    }

    /// Lays single pictures beside each other.
    fn of_files(ctx: &Context, name: &str, files: &[(&str, &[u8])], cell: usize) -> Self {
        let across = (files.len() as f32).sqrt().ceil().max(1.0) as usize;
        let down = files.len().div_ceil(across).max(1);
        let mut full = ColorImage::filled([across * cell, down * cell], Color32::TRANSPARENT);
        let mut at = BTreeMap::new();
        for (n, (key, bytes)) in files.iter().enumerate() {
            let picture = read_png(bytes);
            assert_eq!(picture.resolution(), [cell; 2], "{key} has another size");
            let (x, y) = (n % across, n / across);
            for row in 0..cell {
                let to = (y * cell + row) * across * cell + x * cell;
                full.pixels_mut()[to..to + cell].copy_from_slice(&picture.pixels()[row * cell..(row + 1) * cell]);
            }
            at.insert((*key).to_owned(), vec2(x as f32, y as f32));
        }
        Self::new(ctx, name, full, cell as f32, at)
    }

    fn paint(&self, p: &Painter, key: &str, on: Rect, tint: Color32) {
        let Some(cell) = self.at.get(key) else { return };
        let pixels = on.width() * p.ctx().pixels_per_point();
        // Half as large from 1.6 pixels of the picture for one of the screen.
        let small = (self.cell / pixels.max(1.0) * 1.25).log2().floor().clamp(0.0, 2.0);
        let sheet = &self.sizes[small as usize];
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

pub(crate) fn read_png(bytes: &[u8]) -> ColorImage {
    let mut decoder = png::Decoder::new(std::io::Cursor::new(bytes));
    // Pictures of models keep their colours in a table, which makes them half as large.
    decoder.set_transformations(png::Transformations::EXPAND);
    let mut reader = decoder.read_info().expect("our own picture");
    let mut out = vec![0; reader.output_buffer_size().expect("our own picture")];
    let info = reader.next_frame(&mut out).expect("our own picture");
    let size = [info.width as usize, info.height as usize];
    if info.color_type == png::ColorType::Rgb {
        ColorImage::from_rgb(size, &out[..info.buffer_size()])
    } else {
        ColorImage::from_rgba_unmultiplied(size, &out[..info.buffer_size()])
    }
}

pub(crate) fn halved(p: &ColorImage) -> ColorImage {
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
