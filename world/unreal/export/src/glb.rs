//! Writes shapes as glTF, the one-file kind.

use crate::shapes::{Shape, Stuff};
use serde_json::json;

const FLOAT: u32 = 5126;
const WHOLE: u32 = 5125;

pub fn of(name: &str, shape: &Shape) -> Vec<u8> {
    let mut bytes: Vec<u8> = vec![];
    let (mut views, mut lists, mut parts) = (vec![], vec![], vec![]);
    let mut list = |data: Vec<u8>, count: usize, kind: &str, number: u32, limits: Option<([f32; 3], [f32; 3])>| {
        views.push(json!({"buffer": 0, "byteOffset": bytes.len(), "byteLength": data.len()}));
        bytes.extend(data);
        let mut entry = json!({"bufferView": views.len() - 1, "componentType": number, "count": count, "type": kind});
        if let Some((low, high)) = limits {
            entry["min"] = json!(low);
            entry["max"] = json!(high);
        }
        lists.push(entry);
        lists.len() - 1
    };
    let floats = |v: &mut dyn Iterator<Item = f32>| v.flat_map(f32::to_le_bytes).collect::<Vec<u8>>();
    let materials: Vec<Stuff> = shape.parts.iter().map(|p| p.0).collect();
    for (i, (_, part)) in shape.parts.iter().enumerate() {
        let n = part.points.len();
        let mut limits = ([f32::MAX; 3], [f32::MIN; 3]);
        for p in &part.points {
            for (axis, value) in [p.x, p.y, p.z].into_iter().enumerate() {
                limits.0[axis] = limits.0[axis].min(value);
                limits.1[axis] = limits.1[axis].max(value);
            }
        }
        let places = floats(&mut part.points.iter().flat_map(|p| [p.x, p.y, p.z]));
        let normals = floats(&mut part.normals.iter().flat_map(|p| [p.x, p.y, p.z]));
        let colours = floats(&mut part.colours.iter().flatten().copied());
        let corners = part.corners.iter().flat_map(|c| c.to_le_bytes()).collect();
        parts.push(json!({
            "attributes": {
                "POSITION": list(places, n, "VEC3", FLOAT, Some(limits)),
                "NORMAL": list(normals, n, "VEC3", FLOAT, None),
                "COLOR_0": list(colours, n, "VEC4", FLOAT, None),
            },
            "indices": list(corners, part.corners.len(), "SCALAR", WHOLE, None),
            "material": i,
        }));
    }
    let about = json!({
        "asset": {"version": "2.0", "generator": "world/unreal/export"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"name": name, "primitives": parts}],
        "materials": materials.iter().map(|m| json!({"name": m.name(), "doubleSided": *m == Stuff::Leaf,
            "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.9}})).collect::<Vec<_>>(),
        "accessors": lists,
        "bufferViews": views,
        "buffers": [{"byteLength": bytes.len()}],
    });
    let mut text = about.to_string().into_bytes();
    text.resize(text.len().next_multiple_of(4), b' ');
    let mut out = b"glTF".to_vec();
    out.extend(2u32.to_le_bytes());
    out.extend((12 + 8 + text.len() as u32 + 8 + bytes.len() as u32).to_le_bytes());
    out.extend((text.len() as u32).to_le_bytes());
    out.extend(b"JSON");
    out.extend(text);
    out.extend((bytes.len() as u32).to_le_bytes());
    out.extend(b"BIN\0");
    out.extend(bytes);
    out
}
