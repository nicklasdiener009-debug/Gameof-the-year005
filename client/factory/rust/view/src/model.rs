//! Reads the finished models: one .glb per thing, with its levels of detail and its moving parts.
//!
//! Top nodes are named `<id>_lod0` to `_lod3`. Their children are parts; `extras` say how one moves.
//! All parts of a level become one mesh, so a machine is one draw however many wheels it has.
//! Empty nodes named `smoke_…`, `fire_…` and `light_…` mark where smoke rises, where flames burn and
//! where light shines from. `port_belt_in_1` and `port_belt_out_1` are the openings for goods, and
//! `way_in_1_1`, `way_in_1_2`, … and `way_out_1_1`, … the way between them, in the order goods pass.

use crate::inside::{Stop, Way, Ways};
use crate::mesh::{Mesh, Motion};
use godot::builtin::{Basis, Color, Quaternion, Vector2, Vector3};
use serde_json::Value;
use std::collections::BTreeMap;

#[derive(Clone, Default)]
pub struct Model {
    pub levels: [Mesh; 4],
    pub smoke: Vec<Vector3>,
    pub lights: Vec<Vector3>,
    pub fires: Vec<Vector3>,
    pub ways: Ways,
}

impl Model {
    /// Width, height and depth of the most detailed level.
    pub fn size(&self) -> Vector3 {
        let at = &self.levels[0].at;
        let low = at.iter().copied().reduce(Vector3::coord_min).unwrap_or(Vector3::ZERO);
        at.iter().copied().reduce(Vector3::coord_max).unwrap_or(Vector3::ZERO) - low
    }

    /// The same model, turned, resized and moved.
    pub fn placed(&self, turn: Basis, size: f32, shift: Vector3) -> Self {
        let place = |p: &Vector3| turn * *p * size + shift;
        Self {
            levels: self.levels.each_ref().map(|m| m.placed(turn, size, shift)),
            smoke: self.smoke.iter().map(place).collect(),
            lights: self.lights.iter().map(place).collect(),
            fires: self.fires.iter().map(place).collect(),
            // Only for what goods don't go through.
            ways: Ways::default(),
        }
    }
}

struct File<'a> {
    json: Value,
    bytes: &'a [u8],
}

pub fn read(glb: &[u8]) -> Result<Model, String> {
    let word = |at: usize| -> Result<usize, String> {
        let b = glb.get(at..at + 4).ok_or("the file ends too early")?;
        Ok(u32::from_le_bytes([b[0], b[1], b[2], b[3]]) as usize)
    };
    if glb.get(..4) != Some(b"glTF") {
        return Err("not a .glb file".into());
    }
    let length = word(12)?;
    let json = glb.get(20..20 + length).ok_or("the file ends too early")?;
    let json: Value = serde_json::from_slice(json).map_err(|e| e.to_string())?;
    let start = 20 + length;
    let bytes = glb.get(start + 8..start + 8 + word(start)?).ok_or("the file ends too early")?;
    let file = File { json, bytes };
    let mut model = Model::default();
    let nodes = file.json["nodes"].as_array().ok_or("no nodes")?;
    let top = file.json["scenes"][0]["nodes"].as_array().ok_or("no scene")?;
    let mut marks = Marks::default();
    for node in top.iter().filter_map(|i| nodes.get(i.as_u64()? as usize)) {
        let name = node["name"].as_str().unwrap_or_default();
        let at = vector(&node["translation"]).unwrap_or(Vector3::ZERO);
        if name.starts_with("smoke_") {
            model.smoke.push(at);
        } else if name.starts_with("light_") {
            model.lights.push(at);
        } else if name.starts_with("fire_") {
            model.fires.push(at);
        } else if let Some(rest) = name.strip_prefix("port_belt_") {
            marks.ports.extend(numbered(rest).map(|(out, n, _)| ((out, n), at)));
        } else if let Some(rest) = name.strip_prefix("way_") {
            let e = &node["extras"];
            let share = e["at"].as_f64().map(|s| s as f32);
            let stop = Stop { at, share, hot: e["hot"].as_f64().unwrap_or(0.0) as f32 };
            marks.stops.extend(numbered(rest).map(|k| (k, (stop, e["wait"].as_bool() == Some(true)))));
        } else if let Some(level) = name.rsplit_once("_lod").and_then(|n| n.1.parse::<usize>().ok()) {
            let mesh = model.levels.get_mut(level).ok_or(format!("{name}: only levels 0 to 3 exist"))?;
            for part in node["children"].as_array().into_iter().flatten() {
                let part = nodes.get(part.as_u64().unwrap_or(u64::MAX) as usize).ok_or("a part is missing")?;
                file.add(part, mesh).map_err(|e| format!("{name}: {e}"))?;
            }
        }
    }
    if let Some(i) = model.levels.iter().position(|m| m.at.is_empty()) {
        return Err(format!("level {i} is missing"));
    }
    model.ways = marks.ways(!model.fires.is_empty());
    Ok(model)
}

/// `in_2_3` is the third mark of the second way in. A port has no third part.
fn numbered(name: &str) -> Option<(bool, u32, u32)> {
    let mut parts = name.split('_');
    let out = match parts.next()? {
        "in" => false,
        "out" => true,
        _ => return None,
    };
    Some((out, parts.next()?.parse().ok()?, parts.next().map_or(Some(0), |n| n.parse().ok())?))
}

/// Keys: whether it goes out, number of the opening, number of the mark.
#[derive(Default)]
struct Marks {
    ports: BTreeMap<(bool, u32), Vector3>,
    stops: BTreeMap<(bool, u32, u32), (Stop, bool)>,
}

impl Marks {
    fn ways(&self, hot: bool) -> Ways {
        let mut ways = Ways::default();
        for (&(out, n), &port) in &self.ports {
            let marks: Vec<_> = self.stops.range((out, n, 0)..=(out, n, u32::MAX)).map(|s| *s.1).collect();
            let stops: Vec<_> = marks.iter().map(|m| m.0).collect();
            if out {
                let change = ways.into.first().map_or(0.0, Way::end_share);
                ways.out.push(Way::outwards(port, &stops, change, hot));
            } else {
                ways.into.push(Way::inwards(port, &stops, marks.iter().position(|m| m.1), hot));
            }
        }
        ways
    }
}

fn vector(v: &Value) -> Option<Vector3> {
    let n = |i: usize| v[i].as_f64().map(|n| n as f32);
    Some(Vector3::new(n(0)?, n(1)?, n(2)?))
}

impl File<'_> {
    fn add(&self, node: &Value, to: &mut Mesh) -> Result<(), String> {
        let at = vector(&node["translation"]).unwrap_or(Vector3::ZERO);
        let r = &node["rotation"];
        let turn = match r[3].as_f64() {
            Some(w) => {
                let v = vector(r).unwrap_or(Vector3::ZERO);
                Basis::from_quaternion(Quaternion::new(v.x, v.y, v.z, w as f32).normalized())
            }
            None => Basis::IDENTITY,
        };
        let e = &node["extras"];
        let number = |name: &str| e[name].as_f64().unwrap_or(0.0) as f32;
        let turns = number("turns");
        let reach = number("amplitude").to_radians();
        let phase = (number("phase") / 360.0).rem_euclid(1.0);
        let side = if number("side") < 0.0 { -1.0 } else { 1.0 };
        let sign = if number("sign") < 0.0 { -1.0 } else { 1.0 };
        let motion = match e["motion"].as_str() {
            None => Motion::Still,
            Some("spin") if number("roll_radius") > 0.0 => Motion::Roll { radius: number("roll_radius") },
            Some("spin") => Motion::Spin { turns },
            Some("swing") => Motion::Swing { turns, reach, phase },
            Some("slide") => Motion::Slide { turns, reach: number("amplitude"), phase },
            Some("signal") => Motion::Signal,
            Some("scroll") => Motion::Scroll { sign },
            // How full a store is or how far a gate is open. Nothing tells us that yet.
            Some("level" | "open") => Motion::Still,
            Some(other) => return Err(format!("unknown motion {other}")),
        };
        let mut axis = turn * vector(&e["axis"]).unwrap_or(Vector3::BACK);
        if motion == Motion::Signal {
            axis *= side;
        }
        let first = to.at.len();
        for p in self.json["meshes"][node["mesh"].as_u64().ok_or("a part without a mesh")? as usize]["primitives"]
            .as_array()
            .into_iter()
            .flatten()
        {
            let from = &p["attributes"];
            let places = self.numbers(&from["POSITION"], 3)?;
            let normals = self.numbers(&from["NORMAL"], 3)?;
            let uvs = self.numbers(&from["TEXCOORD_0"], 2)?;
            let colours = if from["COLOR_0"].is_null() { vec![] } else { self.numbers(&from["COLOR_0"], 4)? };
            for corner in self.numbers(&p["indices"], 1)? {
                let i = corner as usize;
                let three = |v: &[f32]| -> Result<Vector3, String> {
                    let v = v.get(i * 3..i * 3 + 3).ok_or("a corner is missing")?;
                    Ok(Vector3::new(v[0], v[1], v[2]))
                };
                let uv = uvs.get(i * 2..i * 2 + 2).ok_or("a corner has no place on the sheet")?;
                let colour = colours.get(i * 4..i * 4 + 4).map_or(Color::WHITE, |c| Color::from_rgb(c[0], c[1], c[2]));
                let brush = crate::mesh::paint(colour).moving(motion, at, axis);
                to.corner(&brush, turn * three(&places)? + at, turn * three(&normals)?);
                to.uv.push(Vector2::new(uv[0], uv[1]));
            }
        }
        // glTF lists corners the other way round than Godot.
        to.flip_from(first);
        Ok(())
    }

    /// The numbers of an accessor, whatever type they are stored in.
    fn numbers(&self, accessor: &Value, parts: usize) -> Result<Vec<f32>, String> {
        let a = &self.json["accessors"][accessor.as_u64().ok_or("something is missing in a mesh")? as usize];
        let view = &self.json["bufferViews"][a["bufferView"].as_u64().ok_or("unsupported: no buffer")? as usize];
        let whole = |v: &Value| v.as_u64().unwrap_or(0) as usize;
        let size = match a["componentType"].as_u64() {
            Some(5121) => 1,
            Some(5123) => 2,
            Some(5125 | 5126) => 4,
            other => return Err(format!("unsupported number type {other:?}")),
        };
        let float = a["componentType"].as_u64() == Some(5126);
        let scale = match (a["normalized"].as_bool(), size) {
            (Some(true), 1) => 255.0,
            (Some(true), 2) => 65535.0,
            _ => 1.0,
        };
        let start = whole(&view["byteOffset"]) + whole(&a["byteOffset"]);
        let step = view["byteStride"].as_u64().map_or(size * parts, |s| s as usize);
        let mut out = Vec::with_capacity(whole(&a["count"]).min(self.bytes.len()) * parts);
        for i in 0..whole(&a["count"]) {
            for k in 0..parts {
                let at = start + i * step + k * size;
                let b = self.bytes.get(at..at + size).ok_or("the file ends too early")?;
                out.push(match *b {
                    [a] => a as f32 / scale,
                    [a, b] => u16::from_le_bytes([a, b]) as f32 / scale,
                    [a, b, c, d] if float => f32::from_le_bytes([a, b, c, d]),
                    [a, b, c, d] => u32::from_le_bytes([a, b, c, d]) as f32,
                    _ => 0.0,
                });
            }
        }
        Ok(out)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// One triangle per level; the part of level 0 spins around a pivot.
    fn file(motion: &str) -> Vec<u8> {
        let mut data: Vec<u8> = vec![];
        for v in [0f32, 0., 0., 1., 0., 0., 0., 1., 0., 0., 0., 1., 0., 0., 1., 0., 0., 1., 0., 0., 1., 0., 0., 1.] {
            data.extend(v.to_le_bytes());
        }
        data.extend([0u8, 0, 1, 0, 2, 0, 0, 0]);
        let mesh = r#"{"primitives":[{"attributes":{"POSITION":0,"NORMAL":1,"TEXCOORD_0":2},"indices":3}]}"#;
        let part =
            format!(r#"{{"mesh":0,"translation":[0,2,0],"extras":{{"motion":"{motion}","axis":[1,0,0],"turns":2}}}}"#);
        let json = format!(
            r#"{{"scenes":[{{"nodes":[1,2,3,4,5]}}],"meshes":[{mesh}],
            "nodes":[{part},{{"name":"a_lod0","children":[0]}},{{"name":"a_lod1","children":[0]}},
            {{"name":"a_lod2","children":[0]}},{{"name":"a_lod3","children":[0]}},{{"name":"smoke_1","translation":[1,5,1]}}],
            "accessors":[{{"bufferView":0,"componentType":5126,"count":3}},{{"bufferView":1,"componentType":5126,"count":3}},
            {{"bufferView":2,"componentType":5126,"count":3}},{{"bufferView":3,"componentType":5123,"count":3}}],
            "bufferViews":[{{"byteOffset":0}},{{"byteOffset":36}},{{"byteOffset":72}},{{"byteOffset":96}}]}}"#
        );
        let mut out = b"glTF\x02\0\0\0\0\0\0\0".to_vec();
        for (kind, body) in [(b"JSON", json.as_bytes()), (b"BIN\0", &data[..])] {
            out.extend((body.len() as u32).to_le_bytes());
            out.extend(kind);
            out.extend(body);
        }
        out
    }

    #[test]
    fn parts_keep_their_place_and_motion() {
        let m = read(&file("spin")).expect("readable");
        assert_eq!(m.smoke, [Vector3::new(1.0, 5.0, 1.0)]);
        let l = &m.levels[0];
        assert_eq!(l.at, [Vector3::new(0., 2., 0.), Vector3::new(0., 3., 0.), Vector3::new(1., 2., 0.)]);
        assert_eq!(l.pivot[0], [0.0, 2.0, 0.0, 1.0]);
        assert_eq!(l.axis[0], [1.0, 0.0, 0.0, 2.0]);
        assert_eq!(l.uv.len(), 3);
        let turned = m.placed(Basis::from_axis_angle(Vector3::UP, std::f32::consts::PI), 2.0, Vector3::UP);
        assert!((turned.levels[0].at[2] - Vector3::new(-2.0, 5.0, 0.0)).length() < 1e-5);
    }

    #[test]
    fn damaged_files_are_refused_and_never_crash() {
        assert!(read(&file("juggle")).is_err());
        let good = file("spin");
        for cut in 0..good.len() {
            assert!(read(&good[..cut]).is_err(), "cut at {cut}");
        }
    }
}
