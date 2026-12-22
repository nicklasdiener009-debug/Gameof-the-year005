//! Makes the plain files Unreal builds the land from. Needs no Unreal.
//!
//!     cargo run --release -- <map pack> <folder>

mod glb;
mod land;
mod math;
mod shapes;
#[cfg(test)]
mod tests;

use ff_terrain::{Pack, CELL_MM};
use std::error::Error;
use std::path::Path;
use std::{env, fs, process};

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let [pack, folder] = args.as_slice() else {
        eprintln!("ff-land-export <map pack> <folder>");
        process::exit(2);
    };
    if let Err(e) = export(Path::new(pack), Path::new(folder)) {
        eprintln!("{e}");
        process::exit(1);
    }
}

fn export(pack: &Path, folder: &Path) -> Result<(), Box<dyn Error>> {
    let pack = Pack::read(&fs::read(pack)?).map_err(|e| format!("the map: {e}"))?;
    let land = &pack.land;
    for part in ["shapes", "water"] {
        // What an older map had must not stay behind.
        match fs::remove_dir_all(folder.join(part)) {
            Err(e) if e.kind() != std::io::ErrorKind::NotFound => return Err(e.into()),
            _ => fs::create_dir_all(folder.join(part))?,
        }
    }
    let heights: Vec<u8> = land::heights(land).iter().flat_map(|h| h.to_le_bytes()).collect();
    fs::write(folder.join("heights.r16"), heights)?;
    picture(&folder.join("ground.png"), land.points(), png::ColorType::Rgb, &land::ground(&pack))?;
    let regions = land::regions(&pack);
    picture(&folder.join("regions.png"), land::REGION_POINTS, png::ColorType::Rgba, &regions)?;
    // The same without a picture around it, for the game itself; and what ff_tile gives it, for tools without a game.
    fs::write(folder.join("regions.bin"), regions)?;
    fs::write(folder.join("kinds.bin"), land.grounds())?;
    let levels = land.water_levels().iter().map(|&w| if w == 0 { land::DRY } else { (land.base_cm() + i32::from(w) - 1) as f32 / 100.0 });
    fs::write(folder.join("levels.f32"), levels.flat_map(f32::to_le_bytes).collect::<Vec<u8>>())?;
    let things = land::things(&pack);
    fs::write(folder.join("things.bin"), land::write_things(&things))?;
    let water = land::water(land);
    for (name, shape) in &water {
        fs::write(folder.join("water").join(format!("{name}.glb")), glb::of(name, shape))?;
    }
    let mut triangles = serde_json::Map::new();
    for (name, shape) in shapes::all() {
        fs::write(folder.join("shapes").join(format!("{name}.glb")), glb::of(name, &shape))?;
        triangles.insert(name.into(), shape.triangles().into());
    }
    let frame = land::frame(land);
    let cell = CELL_MM / 10;
    let first = land.corner_mm() / 10 - frame.before as i32 * cell;
    let about = serde_json::json!({
        "points": frame.points,
        "component": land::COMPONENT,
        "location": [first, first, (land::ZERO + land.base_cm())],
        "scale": [cell, cell, 128],
        "map_points": land.points(),
        "map_corner": land.corner_mm() / 10,
        "regions": pack.regions,
        "water": water.iter().map(|(name, shape)| (name.clone(), bounds(shape))).collect::<serde_json::Map<_, _>>(),
        "things": things.iter().map(|(name, all)| (name.clone(), all.len().into())).collect::<serde_json::Map<_, _>>(),
        "triangles": triangles,
        // What it is, metres north and east, percent; in the order of their numbers.
        "ores": pack.deposits.iter().map(|d| (&pack.resources[usize::from(d.resource)], f64::from(d.z) / 1000.0, f64::from(d.x) / 1000.0, d.purity_pct)).collect::<Vec<_>>(),
    });
    fs::write(folder.join("land.json"), serde_json::to_string_pretty(&about)?)?;
    println!("{about}");
    Ok(())
}

/// Lowest and highest X, Y, Z in cm, as Unreal must find them after reading the shape.
fn bounds(shape: &shapes::Shape) -> serde_json::Value {
    let mut all = [[f32::MAX; 3], [f32::MIN; 3]];
    for p in shape.parts.iter().flat_map(|p| &p.1.points) {
        for (axis, m) in [p.x, p.z, p.y].into_iter().enumerate() {
            all[0][axis] = all[0][axis].min(m * 100.0);
            all[1][axis] = all[1][axis].max(m * 100.0);
        }
    }
    serde_json::json!(all)
}

fn picture(path: &Path, side: usize, colours: png::ColorType, bytes: &[u8]) -> Result<(), Box<dyn Error>> {
    let mut e = png::Encoder::new(std::io::BufWriter::new(fs::File::create(path)?), side as u32, side as u32);
    e.set_color(colours);
    e.set_depth(png::BitDepth::Eight);
    e.write_header()?.write_image_data(bytes)?;
    Ok(())
}
