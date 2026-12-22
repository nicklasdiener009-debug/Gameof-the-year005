//! What the server tells a player about fights.

use ff_api::{Event, PlayerId, TeamId};
use ff_base::Pos;
use ff_protocol::{Blade, OwnFighter, ServerMessage, PARTS};
use ff_world::World;

/// A second: one of these messages will arrive.
const OVER_TICKS: u32 = 20;

/// The drawn swords in sight, and the player's own fighter. When there are none any more, that is said for so many
/// ticks: `still` counts them down.
pub fn fighters(
    world: &World,
    player: PlayerId,
    your_move: u32,
    still: &mut u32,
    sees: impl Fn(TeamId, Pos) -> bool,
) -> Vec<ServerMessage> {
    let (mut you, mut list) = (None, Vec::new());
    for g in world.fights().groups() {
        for (id, f) in g.who.iter().zip(&g.fight.fighters) {
            if *id == player {
                you = Some(OwnFighter { middle: g.field.middle, fighter: *f });
            } else if !f.bare {
                let blade = Blade::of(*id, &g.field, f);
                list.extend(sees(blade.team, blade.pos).then_some(blade));
            }
        }
    }
    if you.is_some() || !list.is_empty() {
        *still = OVER_TICKS;
    } else if *still == 0 {
        return vec![];
    } else {
        *still -= 1;
    }
    ServerMessage::fighters(world.step(), your_move, you, list).collect()
}

/// None for somebody who is whole and stands.
pub fn health(world: &World, player: PlayerId) -> Option<ServerMessage> {
    let (fights, rules) = (world.fights(), world.fights().rules());
    let lies = fights.lies_until(player);
    let Some(hurt) = fights.hurt(player) else {
        return lies.map(|until| ServerMessage::Health { life: 100, parts: vec![100; PARTS], lies: Some(until) });
    };
    // never 0 for somebody who still has a little
    let share = |n: i64, all: i64| ((n * 100 + all - 1) / all.max(1)).clamp(0, 100) as u8;
    let parts = hurt.parts.iter().zip(rules.health).map(|(p, all)| share(*p, all * 100)).collect();
    Some(ServerMessage::Health { life: share(hurt.life, rules.life * 1000), parts, lies })
}

pub fn whole() -> ServerMessage {
    ServerMessage::Health { life: 100, parts: vec![100; PARTS], lies: None }
}

/// How much life somebody loses or gets back is for those whom it concerns. Everybody else sees the blow, and no number.
pub fn as_told(event: &Event, to: PlayerId) -> Event {
    let mut event = event.clone();
    match &mut event {
        Event::Struck { by, who, damage, .. } if *by != to && *who != to => *damage = 0,
        Event::NewBreath { who, life } if *who != to => *life = 0,
        _ => {}
    }
    event
}
