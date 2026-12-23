//! A machine that takes several recipes in turn goes on the same way after a save.

mod common;

use common::lab::Lab;
use ff_api::SiteId;
use ff_base::Reader;
use ff_factory::Factory;

#[test]
fn a_pattern_goes_on_the_same_after_loading() {
    let mut lab = Lab::new();
    let loom = lab.c.find_machine("pattern_loom").unwrap();
    lab.c.machines[usize::from(loom.0)].pattern = 3;
    lab.machine(1, "pattern_loom");
    let chosen = ["linen_cloth", "woven_belting", "wool_cloth"];
    chosen.iter().for_each(|r| drop(lab.recipe(1, r).unwrap()));
    for (item, amount) in [("linen_thread", 16), ("peg", 2), ("linen_cloth", 4), ("rope", 2), ("wool_yarn", 12)] {
        lab.put(1, item, amount).unwrap();
    }
    lab.put(1, "alum", 2).unwrap();
    let save = |f: &Factory| {
        let mut out = vec![];
        f.write_site(SiteId(0), &mut out);
        out
    };
    // Saved in the middle of every turn, and compared with the one that never stopped.
    let mut copy = Factory::new(&lab.c, 1);
    for _ in 0..40 {
        copy.read_site(&lab.c, SiteId(0), &mut Reader::new(&save(&lab.f))).unwrap();
        (0..23).for_each(|_| {
            lab.f.tick(&lab.c);
            copy.tick(&lab.c);
        });
        assert_eq!(save(&lab.f), save(&copy));
    }
}
