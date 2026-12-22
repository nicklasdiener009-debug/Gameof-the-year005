//! Builds meshes in which every corner knows how it moves.

use godot::builtin::{Basis, PackedVector2Array, Rid, VarArray, Vector2};
use godot::builtin::{
    Color, PackedArray, PackedColorArray, PackedFloat32Array, PackedInt32Array, PackedVector3Array, Variant, Vector3,
};
use godot::classes::base_material_3d::{Feature, Flags, TextureChannel, TextureParam};
use godot::classes::rendering_server::{ArrayFormat, ArrayType, PrimitiveType};
use godot::classes::{mesh, ArrayMesh, RenderingServer, StandardMaterial3D, Texture2D};
use godot::obj::{EngineBitfield, EngineEnum, Gd, NewGd, Singleton};
use std::f32::consts::TAU;

/// How a part moves with the drive shaft. One master cycle is [`TURNS`] turns of the shaft, so
/// `turns` must be a multiple of 1 / TURNS; otherwise the part jumps when the cycle starts again.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Motion {
    Still,
    Spin {
        turns: f32,
    },
    /// To and fro, in radians.
    Swing {
        turns: f32,
        reach: f32,
        phase: f32,
    },
    /// To and fro, in metres.
    Slide {
        turns: f32,
        reach: f32,
        phase: f32,
    },
    /// Signal arm: shows the state of the machine.
    Signal,
    /// Glows while the machine runs.
    Fire,
    /// The running surface of a belt.
    Scroll {
        sign: f32,
    },
    /// Turns as fast as the belt that lies on it.
    Roll {
        radius: f32,
    },
}

pub const TURNS: f32 = 8.0;
/// Near belts repeat after this many metres, the length of their picture on the sheet.
pub const BELT_CYCLE: f32 = 4.0;

#[derive(Default, Clone)]
pub struct Mesh {
    pub at: Vec<Vector3>,
    pub normal: Vec<Vector3>,
    pub colour: Vec<Color>,
    /// Place on the texture sheet; empty for shapes without texture.
    pub uv: Vec<Vector2>,
    /// Pivot, then kind of motion plus its phase from 0 to 1.
    pub pivot: Vec<[f32; 4]>,
    /// Axis times reach, then turns.
    pub axis: Vec<[f32; 4]>,
}

/// Where and how the next shapes are added.
#[derive(Clone, Copy)]
pub struct Brush {
    pub colour: Color,
    pub motion: Motion,
    pub pivot: Vector3,
    pub axis: Vector3,
}

pub fn paint(colour: Color) -> Brush {
    Brush { colour, motion: Motion::Still, pivot: Vector3::ZERO, axis: Vector3::BACK }
}

impl Brush {
    pub fn moving(self, motion: Motion, pivot: Vector3, axis: Vector3) -> Self {
        Self { motion, pivot, axis, ..self }
    }
}

impl Mesh {
    pub fn triangles(&self) -> usize {
        self.at.len() / 3
    }

    pub(crate) fn corner(&mut self, b: &Brush, at: Vector3, normal: Vector3) {
        let (kind, reach, turns) = match b.motion {
            Motion::Still => (0.0, 1.0, 0.0),
            Motion::Spin { turns } => (1.0, 1.0, turns),
            Motion::Swing { turns, reach, phase } => (2.0 + phase, reach, turns),
            Motion::Slide { turns, reach, phase } => (3.0 + phase, reach, turns),
            Motion::Signal => (4.0, 1.0, 0.0),
            Motion::Fire => (5.0, 1.0, 0.0),
            Motion::Scroll { sign } => (6.0, 1.0, sign),
            // A whole number of turns per cycle of the belt.
            Motion::Roll { radius } => (7.0, 1.0, (BELT_CYCLE / (TAU * radius)).round()),
        };
        let axis = b.axis * reach;
        self.at.push(at);
        self.normal.push(normal);
        self.colour.push(b.colour);
        self.pivot.push([b.pivot.x, b.pivot.y, b.pivot.z, kind]);
        self.axis.push([axis.x, axis.y, axis.z, turns]);
    }

    pub fn placed(&self, turn: Basis, size: f32, shift: Vector3) -> Self {
        let mut m = self.clone();
        m.at.iter_mut().for_each(|p| *p = turn * *p * size + shift);
        m.normal.iter_mut().for_each(|n| *n = turn * *n);
        for p in &mut m.pivot {
            let to = turn * Vector3::new(p[0], p[1], p[2]) * size + shift;
            *p = [to.x, to.y, to.z, p[3]];
        }
        for (a, p) in m.axis.iter_mut().zip(&m.pivot) {
            // Only what slides has a reach in metres.
            let to = turn * Vector3::new(a[0], a[1], a[2]) * if p[3].floor() == 3.0 { size } else { 1.0 };
            *a = [to.x, to.y, to.z, a[3]];
        }
        m
    }

    /// Turns the triangles from this corner on inside out.
    pub(crate) fn flip_from(&mut self, first: usize) {
        for i in (first..self.at.len()).step_by(3) {
            self.at.swap(i + 1, i + 2);
            self.normal.swap(i + 1, i + 2);
            self.colour.swap(i + 1, i + 2);
            self.pivot.swap(i + 1, i + 2);
            self.axis.swap(i + 1, i + 2);
            self.uv.swap(i + 1, i + 2);
        }
    }

    /// Direction of the texture's x on the surface, which its bumps need.
    fn tangents(&self) -> Vec<[f32; 4]> {
        let mut out = Vec::with_capacity(self.at.len());
        for i in (0..self.at.len()).step_by(3) {
            let (a, b) = (self.at[i + 1] - self.at[i], self.at[i + 2] - self.at[i]);
            let (u, w) = (self.uv[i + 1] - self.uv[i], self.uv[i + 2] - self.uv[i]);
            let area = u.x * w.y - w.x * u.y;
            let along = (a * w.y - b * u.y) * if area < 0.0 { -1.0 } else { 1.0 };
            let across = (b * u.x - a * w.x) * if area < 0.0 { -1.0 } else { 1.0 };
            for n in &self.normal[i..i + 3] {
                let t = (along - *n * n.dot(along)).normalized_or_zero();
                let t = if t == Vector3::ZERO { crate::goods::frame(*n).0 } else { t };
                // Rounded, so that corners with the same direction can be shared.
                let t = (t * 64.0).round() / 64.0;
                out.push([t.x, t.y, t.z, if n.cross(t).dot(across) < 0.0 { 1.0 } else { -1.0 }]);
            }
        }
        out
    }

    /// Corners clockwise as seen from outside, which is the front in Godot.
    pub fn triangle(&mut self, b: &Brush, p: [Vector3; 3]) {
        let normal = (p[2] - p[0]).cross(p[1] - p[0]).normalized_or_zero();
        p.into_iter().for_each(|c| self.corner(b, c, normal));
    }

    pub fn quad(&mut self, b: &Brush, p: [Vector3; 4]) {
        self.triangle(b, [p[0], p[1], p[2]]);
        self.triangle(b, [p[0], p[2], p[3]]);
    }

    /// A box around `middle`, with its own directions x, y, z of half its size.
    pub fn block_along(&mut self, b: &Brush, middle: Vector3, x: Vector3, y: Vector3, z: Vector3, bottom: bool) {
        let c = |i: f32, j: f32, k: f32| middle + x * i + y * j + z * k;
        self.quad(b, [c(-1., 1., -1.), c(1., 1., -1.), c(1., 1., 1.), c(-1., 1., 1.)]);
        self.quad(b, [c(-1., -1., 1.), c(-1., 1., 1.), c(1., 1., 1.), c(1., -1., 1.)]);
        self.quad(b, [c(1., -1., -1.), c(1., 1., -1.), c(-1., 1., -1.), c(-1., -1., -1.)]);
        self.quad(b, [c(1., -1., 1.), c(1., 1., 1.), c(1., 1., -1.), c(1., -1., -1.)]);
        self.quad(b, [c(-1., -1., -1.), c(-1., 1., -1.), c(-1., 1., 1.), c(-1., -1., 1.)]);
        if bottom {
            self.quad(b, [c(-1., -1., 1.), c(1., -1., 1.), c(1., -1., -1.), c(-1., -1., -1.)]);
        }
    }

    pub fn block(&mut self, b: &Brush, middle: Vector3, size: Vector3) {
        let h = size / 2.0;
        self.block_along(b, middle, Vector3::RIGHT * h.x, Vector3::UP * h.y, Vector3::BACK * h.z, false);
    }

    /// A cylinder or cone from `a` to `z`.
    pub fn tube(&mut self, b: &Brush, a: Vector3, z: Vector3, ra: f32, rz: f32, sides: usize) {
        let (x, y, _) = crate::goods::frame((z - a).normalized());
        let ring = |i: usize| {
            let (s, c) = (i as f32 / sides as f32 * TAU).sin_cos();
            x * c + y * s
        };
        for i in 0..sides {
            let (p, q) = (ring(i), ring(i + 1));
            self.quad(b, [a + p * ra, z + p * rz, z + q * rz, a + q * ra]);
            if rz > 0.0 {
                self.triangle(b, [z, z + q * rz, z + p * rz]);
            }
            if ra > 0.0 {
                self.triangle(b, [a, a + p * ra, a + q * ra]);
            }
        }
    }

    /// The mesh as a resource with an ordinary material, for showing one thing without the rest.
    pub fn preview(&self, pictures: &[Gd<Texture2D>]) -> Gd<ArrayMesh> {
        let mut material = StandardMaterial3D::new_gd();
        material.set_flag(Flags::ALBEDO_FROM_VERTEX_COLOR, true);
        if let [colour, normal, orm, glow] = pictures {
            material.set_texture(TextureParam::ALBEDO, colour);
            material.set_feature(Feature::NORMAL_MAPPING, true);
            material.set_texture(TextureParam::NORMAL, normal);
            material.set_metallic(1.0);
            material.set_roughness(1.0);
            material.set_texture(TextureParam::ROUGHNESS, orm);
            material.set_roughness_texture_channel(TextureChannel::GREEN);
            material.set_texture(TextureParam::METALLIC, orm);
            material.set_metallic_texture_channel(TextureChannel::BLUE);
            material.set_feature(Feature::EMISSION, true);
            material.set_texture(TextureParam::EMISSION, glow);
        }
        let mut mesh = ArrayMesh::new_gd();
        let (arrays, format) = self.arrays();
        mesh.add_surface_from_arrays_ex(mesh::PrimitiveType::TRIANGLES, &arrays)
            .flags(mesh::ArrayFormat::from_ord(format.ord()))
            .done();
        mesh.surface_set_material(0, &material);
        mesh
    }

    fn arrays(&self) -> (VarArray, ArrayFormat) {
        let flat = |v: &[[f32; 4]]| PackedFloat32Array::from(v.as_flattened());
        let mut arrays = VarArray::new();
        arrays.resize(ArrayType::MAX.ord() as usize, &Variant::nil());
        // Shared corners are merged, as an imported model has them.
        let tangents = if self.uv.is_empty() { vec![] } else { self.tangents() };
        let (order, first) = self.shared(&tangents);
        fn pick<T: Copy>(from: &[T], first: &[usize]) -> Vec<T> {
            first.iter().map(|&i| from[i]).collect()
        }
        let set = |a: &mut VarArray, t: ArrayType, v: Variant| a.set(t.ord() as usize, &v);
        set(&mut arrays, ArrayType::VERTEX, Variant::from(PackedVector3Array::from(pick(&self.at, &first))));
        set(&mut arrays, ArrayType::NORMAL, Variant::from(PackedVector3Array::from(pick(&self.normal, &first))));
        set(&mut arrays, ArrayType::COLOR, Variant::from(PackedColorArray::from(pick(&self.colour, &first))));
        if !self.uv.is_empty() {
            set(&mut arrays, ArrayType::TEX_UV, Variant::from(PackedVector2Array::from(pick(&self.uv, &first))));
            set(&mut arrays, ArrayType::TANGENT, Variant::from(flat(&pick(&tangents, &first))));
        }
        set(&mut arrays, ArrayType::CUSTOM0, Variant::from(flat(&pick(&self.pivot, &first))));
        set(&mut arrays, ArrayType::CUSTOM1, Variant::from(flat(&pick(&self.axis, &first))));
        set(
            &mut arrays,
            ArrayType::INDEX,
            Variant::from(order.into_iter().collect::<PackedArray<i32>>() as PackedInt32Array),
        );
        const RGBA_FLOAT: u64 = 7;
        let format = RGBA_FLOAT << ArrayFormat::CUSTOM0_SHIFT.ord() | RGBA_FLOAT << ArrayFormat::CUSTOM1_SHIFT.ord();
        (arrays, ArrayFormat::from_ord(format))
    }

    /// Sends the mesh to the graphics card with one material.
    pub fn upload(&self, material: Rid) -> Rid {
        let mut rs = RenderingServer::singleton();
        let mesh = rs.mesh_create();
        // A level without anything to show is an empty mesh.
        if self.at.is_empty() {
            return mesh;
        }
        let (arrays, format) = self.arrays();
        rs.mesh_add_surface_from_arrays_ex(mesh, PrimitiveType::TRIANGLES, &arrays).compress_format(format).done();
        rs.mesh_surface_set_material(mesh, 0, material);
        mesh
    }

    fn shared(&self, tangents: &[[f32; 4]]) -> (Vec<i32>, Vec<usize>) {
        let mut seen = std::collections::HashMap::new();
        let mut first = vec![];
        let order = (0..self.at.len())
            .map(|i| {
                let bits = |v: Vector3| [v.x.to_bits(), v.y.to_bits(), v.z.to_bits()];
                let c = self.colour[i];
                let key = (
                    bits(self.at[i]),
                    bits(self.normal[i]),
                    [c.r, c.g, c.b, c.a].map(f32::to_bits),
                    self.pivot[i].map(f32::to_bits),
                    self.axis[i].map(f32::to_bits),
                    self.uv.get(i).map(|u| [u.x.to_bits(), u.y.to_bits()]),
                    tangents.get(i).map(|t| t.map(f32::to_bits)),
                );
                *seen.entry(key).or_insert_with(|| {
                    first.push(i);
                    first.len() as i32 - 1
                })
            })
            .collect();
        (order, first)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn closed_shapes_face_outwards() {
        let mut m = Mesh::default();
        let b = paint(Color::WHITE);
        m.block_along(&b, Vector3::ZERO, Vector3::RIGHT, Vector3::UP, Vector3::BACK, true);
        m.tube(&b, Vector3::new(0.0, -1.0, 0.0), Vector3::new(0.0, 1.0, 0.0), 1.0, 0.5, 9);
        m.tube(&b, Vector3::new(-1.0, 0.0, 0.0), Vector3::new(1.0, 0.0, 0.0), 1.0, 1.0, 6);
        for (p, n) in m.at.iter().zip(&m.normal) {
            assert!(p.dot(*n) > 0.0, "{p} faces {n}");
        }
        for t in m.at.chunks(3).zip(m.normal.chunks(3)) {
            assert!((t.0[2] - t.0[0]).cross(t.0[1] - t.0[0]).dot(t.1[0]) > 0.0);
        }
    }
}
