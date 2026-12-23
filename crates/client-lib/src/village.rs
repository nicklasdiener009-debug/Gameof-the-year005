//! What the villages make for a small team, as seen from one of its chests.

use ff_api::{BuildKind, EntityId};
use ff_base::TICKS_PER_SECOND;
use ff_client_core::{Client, Shape};
use ff_content::{Content, ItemId, RecipeId};
use serde_json::{json, Value};
use std::collections::BTreeSet;

/// Whether the villages could bring something to this chest: not to a team that gets no help.
pub fn open_here(client: &Client, here: EntityId) -> bool {
    let news = &client.progress().village;
    let Some(building) = client.building().get(here) else { return false };
    let Shape::Block { kind: BuildKind::Machine { id }, .. } = building.shape else { return false };
    let store = client.content().machine(id).is_some_and(ff_content::Machine::is_open_store);
    store && building.team == client.team() && (news.most > 0 || !news.goods.is_empty())
}

/// The recipes behind one piece of a good, without those that make what is brought already.
fn spared(content: &Content, known: &BTreeSet<RecipeId>, brought: &BTreeSet<ItemId>, item: ItemId) -> usize {
    let usual = |item: ItemId| {
        let own = content.item(item).and_then(|i| content.find_recipe(&i.id)).filter(|r| known.contains(r));
        let makes =
            |r: &&RecipeId| content.recipe(**r).and_then(|r| r.outputs.first()).is_some_and(|(made, _)| *made == item);
        own.or_else(|| known.iter().find(makes).copied())
    };
    let (mut steps, mut open) = (BTreeSet::new(), vec![item]);
    while let Some(next) = open.pop() {
        if next != item && brought.contains(&next) {
            continue;
        }
        let Some(recipe) = usual(next).filter(|r| steps.insert(*r)) else { continue };
        open.extend(content.recipe(recipe).into_iter().flat_map(|r| &r.inputs).map(|(i, _)| *i));
    }
    steps.len()
}

pub fn answer(client: &Client, here: EntityId) -> Value {
    if !open_here(client, here) {
        return Value::Null;
    }
    let content = client.content();
    let news = &client.progress().village;
    let stage = client.progress().stage;
    let number = |key: &str| content.balance.get(key).copied().unwrap_or(0);
    let rate = |item: ItemId| {
        let (pieces, ticks) = content.village_rate(item, stage)?;
        // A load every ten seconds is never more than the chest is filled to.
        let most = f64::from(content.item(item)?.stack) * number("village_stacks") as f64 * 6.0;
        Some((pieces as f64 * (60 * TICKS_PER_SECOND) as f64 / ticks as f64).min(most))
    };
    let name = |item: ItemId| content.item(item).map_or("", |i| i.id.as_str());
    let goods: Vec<Value> = news
        .goods
        .iter()
        .enumerate()
        .map(|(n, g)| {
            json!({"item": name(g.item), "here": g.store == here, "per_min": rate(g.item),
                   "waits": n >= news.most as usize})
        })
        .collect();
    let brought: BTreeSet<ItemId> = news.goods.iter().map(|g| g.item).collect();
    let known: BTreeSet<RecipeId> =
        client.unlocks().into_iter().filter_map(|u| content.unlock(u)).flat_map(|u| &u.recipes).copied().collect();
    let mut choices: Vec<(usize, ItemId, f64)> = known
        .iter()
        .filter_map(|r| content.recipe(*r)?.outputs.first().map(|(item, _)| (*r, *item)))
        // By its usual recipe, as the server asks for it.
        .filter(|(r, item)| !brought.contains(item) && content.find_recipe(name(*item)) == Some(*r))
        .filter_map(|(_, item)| Some((spared(content, &known, &brought, item), item, rate(item)?)))
        .collect();
    choices.sort_by_key(|(steps, item, _)| (std::cmp::Reverse(*steps), *item));
    let choices: Vec<Value> = choices
        .into_iter()
        .map(|(steps, item, per_min)| json!({"item": name(item), "steps": steps, "per_min": per_min}))
        .collect();
    let now = client.moment().0;
    let rests: Vec<u64> =
        news.rest.iter().filter(|t| **t > now).map(|t| (t - now).div_ceil(60 * TICKS_PER_SECOND)).collect();
    let used = news.goods.len() + rests.len();
    json!({"goods": goods, "choices": choices, "most": news.most, "next_in": news.next_in, "rests": rests,
           "free": (news.most as usize).saturating_sub(used), "rest_min": number("village_rest_minutes"),
           "stacks": number("village_stacks")})
}
