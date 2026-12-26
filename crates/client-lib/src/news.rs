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
        Event::Unlocked { unlock } => {
            let u = content.unlock(*unlock)?;
            // What it opens, as the path's page names it, for the pictures of the moment.
            let gets: Vec<[&str; 2]> = (u.machines.iter().filter_map(|m| Some(["machine", &*content.machine(*m)?.id])))
                .chain(u.transports.iter().filter_map(|t| Some(["transport", &*content.transport(*t)?.id])))
                .chain(u.structures.iter().filter_map(|s| Some(["structure", &*content.structure(*s)?.id])))
                .chain(u.recipes.iter().filter_map(|r| Some(["recipe", &*content.recipe(*r)?.id])))
                .collect();
            json!({"what": "unlocked", "unlock": u.id, "gets": gets})
        }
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
        Event::Danger { hunted: true, .. } => json!({"what": "hunted"}),
        Event::Danger { level, .. } => json!({"what": if *level > 1 { "danger_high" } else { "danger" }}),
        // What is otherwise only heard. The menus show these to whoever asked for subtitles.
        Event::Noticed { who, .. } if Some(*who) == client.player() => json!({"what": "caption_noticed"}),
        Event::Loosed { by, .. } if Some(*by) != client.player() => json!({"what": "caption_arrow"}),
        Event::SpellAimed { by, .. } if Some(*by) != client.player() => json!({"what": "caption_spell"}),
        Event::HorseDown { .. } => json!({"what": "caption_horse"}),
        Event::CallBegan { .. } => json!({"what": "caption_call"}),
        Event::FindFell { .. } => json!({"what": "caption_find"}),
        _ => return None,
    })
}
