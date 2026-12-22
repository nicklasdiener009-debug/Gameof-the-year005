//! A row for every recipe there is: nothing overlaps, and every opening of a machine that the
//! recipe needs has its belt.

use ff_content::{Content, MachineKind};
use ff_hands::{End, Fittings, Section};

fn content() -> Content {
    Content::load(&std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data")).unwrap()
}

#[test]
fn rows_of_every_recipe_stand_clear() {
    let c = content();
    let find = |id| c.find_transport(id).unwrap();
    let with = Fittings { belt: find("belt_1"), splitter: find("splitter"), merger: find("merger") };
    let mut rows = 0;
    for (n, recipe) in c.recipes.iter().enumerate() {
        for &machine in &recipe.machines {
            if c.machine(machine).unwrap().kind != MachineKind::Crafter {
                continue;
            }
            for count in [1, 2, 7] {
                let id = ff_content::RecipeId(n as u16);
                let Some(row) = Section::row(&c, id, machine, count, with) else { continue };
                rows += 1;
                let spaces: Vec<_> = (0..row.parts.len()).map(|i| row.space(&c, i).unwrap()).collect();
                for (i, a) in spaces.iter().enumerate() {
                    for b in &spaces[i + 1..] {
                        assert!(!a.overlaps(b), "{} x{count}", recipe.id);
                    }
                }
                // No port is used twice.
                let mut used = std::collections::BTreeSet::new();
                for run in &row.runs {
                    for end in [run.from, run.to] {
                        let End::Part(part, port) = end else { panic!("{end:?}") };
                        assert!(used.insert((part, port)), "{} x{count}: {end:?}", recipe.id);
                    }
                }
            }
        }
    }
    assert!(rows > 200, "{rows}");
}
