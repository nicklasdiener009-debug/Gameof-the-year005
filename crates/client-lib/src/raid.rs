//! The raid that goes on, for the display during play: whom the team raids and how far off
//! they are, the sack, the walls, and signs in the world for what must not be missed.

use crate::real::metres;
use ff_api::BuildKind;
use ff_base::{Pos, TICKS_PER_SECOND};
use ff_client_core::Shape;
use ff_client_core::{AlarmKind, Client};
use ff_content::ItemId;
use serde_json::{json, Value};

/// Signs float so high over the ground.
const OVER_LAND_MM: i32 = 3000;
const OVER_PART_MM: i32 = 800;

/// `Me::feet` are millimetres.
const FEET: f64 = 1000.0;

/// Null while the team is in no raid.
pub fn sight(client: &Client) -> Value {
    let Some(s) = client.raid_sight() else { return Value::Null };
    let content = client.content();
    let now = client.moment().0;
    let seconds = |tick: u64| tick.saturating_sub(now) as f64 / TICKS_PER_SECOND as f64;
    let item = |id: Option<ItemId>| id.and_then(|id| content.item(id)).map_or("", |i| &*i.id);
    let attack = s.attack.map(|a| {
        let feet = client.me().feet;
        let to = |p: Pos| json!({"dx": metres(p.x) - feet[0] / FEET, "dz": metres(p.z) - feet[2] / FEET});
        json!({
            "to": a.land.map(to),
            "inside": a.inside,
            "fell": a.fell,
            "full": a.full,
            "from_s": seconds(a.from),
            "sack_pct": (a.sack.saturating_mul(100)).checked_div(a.most).unwrap_or(0),
            "pull_s": a.pulled.map(seconds),
            "carries": item(a.carries),
        })
    });
    // The one looked at. Its cracks tell more than a list would.
    let wall = client.looks_at().and_then(|e| s.walls.iter().find(|w| w.0 == e)).and_then(|(entity, pct)| {
        let Shape::Block { kind: BuildKind::Structure { id }, .. } = client.building().get(*entity)?.shape else {
            return None;
        };
        Some(json!({"id": content.structure(id)?.id, "pct": pct}))
    });
    // Only for raiders: a guest who looks round a base is not told how to rob it.
    let defence = client.defence_ahead().filter(|_| s.attack.is_some_and(|a| a.inside));
    let defence = defence.map(|(entity, helps, have)| {
        let what = crate::glance::place_of_any(client, entity);
        json!({"kind": what["kind"], "id": what["id"], "helps": item(Some(helps)), "have": have})
    });
    json!({
        "ends_s": seconds(s.ends),
        // Names are data from other computers.
        "foes": s.foes.iter().map(|n| crate::real::name_of(n)).collect::<Vec<_>>().join(", "),
        "attack": attack,
        "raided": s.raided,
        "stolen": item(s.stolen),
        "lies_s": s.lying.first().map(|l| seconds(l.1)),
        "wall": wall,
        "defence": defence,
    })
}

/// Signs in the world, as `sights` lists them.
pub fn signs(client: &Client) -> Vec<Value> {
    let sign = |kind: &str, p: Pos| json!({"kind": kind, "at": [metres(p.x), metres(p.y), metres(p.z)]});
    let mut all = vec![];
    if let Some(s) = client.raid_sight() {
        let land = s.attack.filter(|a| !a.inside && !a.fell).and_then(|a| a.land);
        all.extend(land.map(|p| {
            let y = client.land().land().height(p.x, p.z).saturating_add(OVER_LAND_MM);
            sign("raid_land", Pos { y, ..p })
        }));
        let over = |p: Pos| Pos { y: p.y.saturating_add(OVER_PART_MM), ..p };
        all.extend(s.lying.iter().map(|l| sign("raid_part", over(l.0))));
    }
    all.extend(client.alarms().iter().map(|a| {
        let kind = match a.kind {
            AlarmKind::Wall => "raid_wall",
            AlarmKind::Rang => "raid_alarm",
            AlarmKind::Stolen => "raid_stolen",
        };
        sign(kind, a.pos)
    }));
    all
}
