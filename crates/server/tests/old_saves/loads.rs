//! Every kept save loads with the content of today and plays on.

use crate::keep::{self, Kept};
use crate::summary::{self, hash};
use ff_base::{Section, Wire, STEPS_PER_TICK};
use ff_content::{Content, ItemId};
use ff_save::{Head, State};
use ff_server::Game;
use std::collections::BTreeMap;
use std::sync::Arc;

const TICKS: u64 = 1000;

/// Items of a save that the content no longer has. `Content::renumber` knows what they
/// became, if anything says so.
fn gone(content: &Content, sections: &[Section]) -> Vec<String> {
    let names = sections.iter().find(|s| keep::name(s.id) == "names").unwrap();
    let old = BTreeMap::<u8, Vec<String>>::from_bytes(&names.bytes).unwrap();
    let today = content.renumber(&old);
    let items = old[&ItemId::KIND].iter().zip(&today.0[&ItemId::KIND]);
    items.filter(|(_, number)| number.is_none()).map(|(id, _)| id.clone()).collect()
}

/// Loads, compares, plays 1,000 ticks, saves and loads again. `same` when the content is
/// the one that the save was made with.
fn plays_on(kept: &Kept, content: &Arc<Content>, same: bool) -> Result<Game, String> {
    let (head, sections) = kept.decode();
    let gone = gone(content, &sections);
    if !gone.is_empty() {
        return Err(format!(
            "the content no longer has the items {}. Old worlds hold them: put them back, or say in \
             content/renames.json what they become",
            gone.join(", ")
        ));
    }
    let mut game = keep::load(content, sections)?;
    let [_, always, that_day] = summary::parts(&kept.text);
    let mut lost = summary::lost(&always, &summary::always(&game));
    if same {
        lost.extend(summary::lost(&that_day, &summary::that_day(&game)));
    }
    if !lost.is_empty() {
        return Err(format!("no longer true after loading:\n{}", lost.join("\n")));
    }
    // With other content some runs in machines count with other recipes than they began
    // with (see `World::imbalance`). Then only nothing more may appear or vanish.
    let before = game.world.imbalance();
    if same && !before.is_empty() {
        return Err(format!("appeared or vanished while loading: {before:?}"));
    }
    (0..TICKS * STEPS_PER_TICK).for_each(|_| game.advance());
    if game.world.imbalance() != before {
        return Err(format!("appeared or vanished in play: {:?}, before {before:?}", game.world.imbalance()));
    }
    let sections = game.sections();
    let new = Head::new(game.step(), head.world, content.hash, &sections);
    let (_, sections) = ff_save::decode(&ff_save::encode(&new, &sections)).map_err(|e| e.to_string())?;
    let again = keep::load(content, sections)?;
    if hash(&again) != new.hash || new.step != head.step + TICKS * STEPS_PER_TICK {
        return Err("saved and loaded again it is another world".into());
    }
    Ok(game)
}

#[test]
fn every_kept_save_plays_on() {
    let content = Arc::new(keep::today());
    let all = keep::all();
    assert!(!all.is_empty());
    crate::side_by_side(&all, |kept| {
        let (head, _) = kept.decode();
        let first = summary::parts(&kept.text)[0].clone();
        assert_eq!(first[..2], [format!("step {}", head.step), format!("state hash {:?}", head.hash)]);
        let result = plays_on(kept, &content, head.content == content.hash);
        result.unwrap_or_else(|e| panic!("{}.save with the content of today: {e}", kept.number));
    });
}

/// What people change every day. None of it may cost a world.
#[test]
fn numbers_and_new_things_may_change() {
    let mut files = keep::files_of_today();
    let new = |text: &str| text.as_bytes().to_vec();
    // First and last in the alphabet, so that all other numbers move.
    files.insert(
        "items/new.json".into(),
        new(r##"[{"id": "aaa", "name": "A", "form": "solid", "stack": 10, "stage": "settlement"},
                {"id": "zzz", "name": "Z", "form": "liquid", "stage": "settlement", "color": "#000000"}]"##),
    );
    files.insert(
        "recipes/new.json".into(),
        new(r#"[{"id": "aaa", "stage": "settlement", "machines": ["shaping_bench"], "duration_ms": 1000,
                 "inputs": [{"item": "plank", "amount": 1}], "outputs": [{"item": "aaa", "amount": 1}]}]"#),
    );
    let fresh = || Content::from_files(&files).unwrap();
    type Change = (&'static str, fn(&mut Content));
    let changes: [Change; 8] = [
        ("new things", |_| {}),
        ("smaller stacks", |c| c.items.iter_mut().for_each(|i| i.stack = i.stack.div_ceil(4))),
        ("dearer recipes", |c| {
            c.recipes.iter_mut().flat_map(|r| &mut r.inputs).for_each(|(_, n)| *n *= 3);
            c.recipes.iter_mut().for_each(|r| r.ticks *= 2);
        }),
        ("cheaper and quicker recipes", |c| {
            c.recipes.iter_mut().flat_map(|r| &mut r.inputs).for_each(|(_, n)| *n = 1);
            c.recipes.iter_mut().for_each(|r| r.ticks = 1);
        }),
        ("other ingredients", |c| {
            let aaa = c.find_item("aaa").unwrap();
            c.recipes.iter_mut().filter(|r| !r.inputs.iter().any(|i| i.0 == aaa)).for_each(|r| r.inputs[0].0 = aaa);
        }),
        ("power", |c| c.machines.iter_mut().for_each(|m| m.generates_w /= 3)),
        ("smaller and dearer machines", |c| {
            for m in &mut c.machines {
                (m.slots, m.tank_l) = (m.slots.div_ceil(3), m.tank_l.div_ceil(50));
                m.build_cost.iter_mut().for_each(|(_, n)| *n *= 2);
                m.tiers.clear();
                m.speed_curve.retain(|(speed, _)| *speed <= 100);
            }
            for t in &mut c.transports {
                (t.slots, t.gap_ticks, t.rules_per_exit) = (t.slots.div_ceil(3), t.gap_ticks * 2, 1);
            }
        }),
        ("cheaper stages", |c| {
            c.stages.iter_mut().flat_map(|s| &mut s.delivery).for_each(|(_, n)| *n = 1);
            c.unlocks.iter_mut().flat_map(|u| &mut u.cost).for_each(|(_, n)| *n = 1);
        }),
    ];
    let all = keep::all();
    let each: Vec<(&Kept, &Change)> = all.iter().flat_map(|kept| changes.iter().map(move |c| (kept, c))).collect();
    crate::side_by_side(&each, |&(kept, (what, change))| {
        let mut content = fresh();
        change(&mut content);
        let result = plays_on(kept, &Arc::new(content), false);
        result.unwrap_or_else(|e| panic!("{}.save with {what}: {e}", kept.number));
    });
}

/// An item that only the save knows is the same as one that was taken out of the content.
#[test]
fn an_item_may_not_vanish() {
    let content = Arc::new(keep::today());
    for mut kept in keep::all() {
        let (head, mut sections) = kept.decode();
        let names = sections.iter_mut().find(|s| keep::name(s.id) == "names").unwrap();
        let mut old = BTreeMap::<u8, Vec<String>>::from_bytes(&names.bytes).unwrap();
        let items = old.get_mut(&ItemId::KIND).unwrap();
        let plank = items.iter_mut().find(|i| *i == "plank").unwrap();
        *plank = "plank_of_old".into();
        names.bytes = old.to_bytes();
        kept.bytes = ff_save::encode(&Head::new(head.step, head.world, head.content, &sections), &sections);
        let why = plays_on(&kept, &content, false).err().unwrap();
        assert!(why.contains("plank_of_old") && why.contains("renames.json"), "{why}");
        // Nor does the server open such a world and lose the planks.
        assert!(keep::load(&content, sections).is_err());
    }
}
