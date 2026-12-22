use crate::land::{self, write_things, ZERO};
use crate::shapes::{self, Stuff};
use ff_terrain::{Land, Pack, CELL_MM};

fn hills() -> Land {
    let mut land = Land::made_up(2, |x, z| 500 + x / 700 - z / 300 + (x / 1000 * (z / 1000)) / 900);
    land.set_water(|x, z| (x < -40_000 && z > 0).then_some(900));
    land
}

/// The landscape Unreal builds from the file is the land of the simulation, to the centimetre.
#[test]
fn heights_are_where_unreal_looks_for_them() {
    let land = hills();
    let (f, h) = (land::frame(&land), land::heights(&land));
    assert_eq!((f.points - 1) % land::COMPONENT, 0);
    assert_eq!(h.len(), f.points * f.points);
    let first = land.corner_mm() - f.before as i32 * CELL_MM;
    for (i, &raw) in h.iter().enumerate() {
        let (north, east) = (first + (i % f.points) as i32 * CELL_MM, first + (i / f.points) as i32 * CELL_MM);
        if land.inside(east, north) {
            // What Unreal does with it, at a scale of 128 and the location of land.json.
            let z = (i32::from(raw) - ZERO) + ZERO + land.base_cm();
            assert_eq!(z * 10, land.height(east, north), "at {east} {north}");
        }
    }
}

#[test]
fn water_covers_what_the_simulation_calls_wet() {
    let land = hills();
    let mut seen = 0;
    for (_, shape) in land::water(&land) {
        let part = &shape.parts[0].1;
        for t in part.corners.chunks_exact(3) {
            let [a, b, c] = [0, 1, 2].map(|i| part.points[t[i] as usize]);
            assert!((b - a).cross(c - a).y > 0.0, "water must face up");
            let m = (a + b + c) * (1000.0 / 3.0);
            let level = land.water(m.z as i32, m.x as i32).expect("dry in the simulation");
            assert!((level as f32 - m.y).abs() < 11.0, "{level} {}", m.y);
            seen += 1;
        }
    }
    assert!(seen > 50, "{seen}");
}

#[test]
fn shapes_are_whole_and_closed_enough() {
    for (name, shape) in shapes::all() {
        assert!(shape.triangles() < 40_000, "{name} has {}", shape.triangles());
        for (stuff, part) in &shape.parts {
            assert!(part.points.len() == part.normals.len() && part.points.len() == part.colours.len());
            let mut inward = 0;
            for t in part.corners.chunks_exact(3) {
                let [a, b, c] = [0, 1, 2].map(|i| t[i] as usize);
                let front = (part.points[b] - part.points[a]).cross(part.points[c] - part.points[a]);
                inward += usize::from(front.dot(part.normals[a] + part.normals[b] + part.normals[c]) < 0.0);
            }
            // Leaves are seen from both sides and lit like the crown; everything else has a front.
            if *stuff != Stuff::Leaf {
                assert!(inward * 50 < part.corners.len() / 3, "{name} {stuff:?}: {inward} inside out");
            }
            for (p, n) in part.points.iter().zip(&part.normals) {
                assert!(p.length() < 20.0 && (n.length() - 1.0).abs() < 0.01, "{name} {stuff:?} {p:?} {n:?}");
            }
        }
    }
}

#[test]
fn every_kind_of_thing_has_a_shape() {
    let names: Vec<_> = shapes::all().iter().map(|s| s.0).collect();
    for kind in ["oak", "pine", "birch", "dead_tree", "boulder", "stone", "ore"] {
        assert!(names.contains(&kind), "{kind}");
    }
}

#[test]
fn files_come_out_the_same_every_time() {
    let pack = Pack::bare(hills());
    assert_eq!(land::ground(&pack), land::ground(&pack));
    assert_eq!(land::regions(&pack).len(), land::REGION_POINTS * land::REGION_POINTS * 4);
    assert_eq!(&write_things(&land::things(&pack))[..4], b"FFTH");
    for ((name, a), (_, b)) in shapes::all().iter().zip(&shapes::all()) {
        assert_eq!(crate::glb::of(name, a), crate::glb::of(name, b));
    }
}
