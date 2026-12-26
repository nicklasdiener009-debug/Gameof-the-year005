//! What happened a moment ago, as the menus tell it: a word for it (`news.<what>` in their
//! texts) with whatever stands in that line. Nothing for what is seen or heard anyway.

use crate::glance::place;
use ff_api::{Event, RaidSide};
use ff_client_core::Client;
use ff_content::ItemId;
use serde_json::{json, Value};

/// For [`ff_menus::Menus::hear`].
pub fn news(client: &Client, event: &Event) -> Option<Value> {
    let content = client.content();
    let item = |id: &ItemId| content.item(*id).map_or("", |i| &*i.id);
    Some(match event {
        // Other teams' comings and goings are theirs to know.
        Event::Joined { player, name, team } if *team == client.team() => {
            json!({"what": "joined", "player": player.0, "name": name, "me": Some(*player) == client.player()})
        }
        Event::Left { player } => json!({"what": "left", "player": player.0}),
        Event::Crafted { item: id, amount } => json!({"what": "crafted", "item": item(id), "n": amount}),
        Event::Unlocked { unlock } => json!({"what": "unlocked", "unlock": content.unlock(*unlock)?.id}),
        Event::StageReached { stage } => json!({"what": "stage", "stage": content.stage(*stage)?.id}),
        Event::Finished {} => json!({"what": "finished"}),
        Event::SignedUp { hour, agreed, needed } => {
            json!({"what": "signed_up", "hour": hour, "n": agreed, "of": needed})
        }
        Event::SignUpClosed { hour, enough } => {
            json!({"what": if *enough { "raid_on" } else { "too_few" }, "hour": hour})
        }
        Event::NoRaid { hour } => json!({"what": "no_raid", "hour": hour}),
        Event::RaidStarted { side: RaidSide::Raided {}, .. } => json!({"what": "raiders"}),
        Event::RaidStarted { .. } => json!({"what": "raiding"}),
        Event::RaidEnded { counted, .. } => json!({"what": if *counted { "raid_over" } else { "raid_void" }}),
        Event::WallAttacked { structure } => json!({"what": "wall_attacked", "at": place(client, *structure)}),
        Event::WallBroken { structure } => json!({"what": "wall_broken", "at": place(client, *structure)}),
        Event::WallStands { structure } => json!({"what": "wall_stands", "at": place(client, *structure)}),
        Event::PartStolen { machine, item: id } => {
            json!({"what": "part_stolen", "item": item(id), "at": place(client, *machine)})
        }
        Event::PartDropped { .. } => json!({"what": "part_dropped"}),
        Event::PartBack { machine } => json!({"what": "part_back", "at": place(client, *machine)}),
        Event::PartLost { item: id, .. } => json!({"what": "part_lost", "item": item(id)}),
        Event::AlarmRang { tool, raiders, .. } => match raiders {
            Some(n) => json!({"what": "alarm_seen", "n": n, "at": place(client, *tool)}),
            None => json!({"what": "alarm", "at": place(client, *tool)}),
        },
        Event::InSack { item: id, amount, .. } => json!({"what": "in_sack", "item": item(id), "n": amount}),
        Event::ToolBeaten { tool } => json!({"what": "tool_beaten", "at": place(client, *tool)}),
        Event::WasFalse { .. } => json!({"what": "was_false"}),
        Event::WasReal { .. } => json!({"what": "was_real"}),
        Event::CartRobbed { .. } => json!({"what": "cart_robbed"}),
        Event::TripOver { out } => json!({"what": if *out { "trip_home" } else { "trip_lost" }}),
        Event::BroughtHome { goods, learnt, places } => {
            let goods: Vec<Value> = goods.iter().map(|(id, n)| json!({"item": item(id), "amount": n})).collect();
            let learnt: Vec<&str> = learnt.iter().filter_map(|u| content.unlock(*u)).map(|u| &*u.id).collect();
            json!({"what": "brought_home", "goods": goods, "learnt": learnt, "places": places})
        }
        Event::WagonsSetOut {} => json!({"what": "wagons"}),
        Event::FloodRises { part, seconds } => json!({"what": match (*part, *seconds) {
            (0, 0) => "flood",
            (0, _) => "flood_soon",
            (_, 0) => "flood_higher",
            (_, _) => "flood_higher_soon",
        }}),
        Event::Danger { hunted: true, .. } => json!({"what": "hunted"}),
        Event::Danger { level, .. } => json!({"what": if *level > 1 { "danger_high" } else { "danger" }}),
        _ => return None,
    })
}
