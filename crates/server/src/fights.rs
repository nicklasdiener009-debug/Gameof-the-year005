//! What the server tells a player about fights.

use ff_api::{PlayerId, TeamId};
use ff_base::Pos;
use ff_combat::{Fighter, OPEN, RECOVER, SWING, WIND};
use ff_protocol::{Blade, Doing, OwnFighter, ServerMessage, PARTS};
use ff_world::{Group, World};

/// The drawn swords in sight, and the player's own fighter.
pub fn fighters(
    world: &World,
    player: PlayerId,
    your_move: u32,
    sees: impl Fn(TeamId, Pos) -> bool,
) -> impl Iterator<Item = ServerMessage> {
    let (mut you, mut list) = (None, Vec::new());
    for g in world.fights().groups() {
        for (id, f) in g.who.iter().zip(&g.fight.fighters) {
            if *id == player {
                you = Some(OwnFighter { middle: g.field.middle, fighter: *f });
            } else if !f.bare {
                let blade = blade(g, *id, f);
                list.extend(sees(blade.team, blade.pos).then_some(blade));
            }
        }
    }
    ServerMessage::fighters(world.step(), your_move, you, list)
}

/// A fight counts x and angles to the left, the world to the right.
fn blade(g: &Group, player: PlayerId, f: &Fighter) -> Blade {
    let short = |n: i64| n.clamp(i16::MIN.into(), i16::MAX.into()) as i16;
    let long = |n: i64| n.clamp(i32::MIN.into(), i32::MAX.into()) as i32;
    let (mut pos, turn) = g.field.stands(f);
    // on a stair the body is still on its way
    pos.y -= long(f.sunk / 100);
    let doing = match f.phase {
        _ if !f.alive => Doing::Lies {},
        WIND => Doing::WindsUp { stab: f.stab, steps: (-f.spent).clamp(0, 255) as u8 },
        SWING => Doing::Strikes { stab: f.stab },
        RECOVER => Doing::Recovers {},
        OPEN => Doing::Reels {},
        _ if f.dodge > 0 => Doing::StepsAside {},
        _ if f.braced => Doing::Guards {},
        _ => Doing::Nothing {},
    };
    let guards = doing == Doing::Guards {};
    Blade {
        player,
        team: TeamId(f.team as u16),
        pos,
        turn,
        going: (short(-(f.vx + f.kx) / 100), short((f.vz + f.kz) / 100)),
        yaw: short(-f.yaw / 10),
        pitch: short(f.pitch / 10),
        yaw_speed: long(-f.wy / 10),
        pitch_speed: long(f.wp / 10),
        reach: short(f.reach / 100),
        lift: short(f.lift / 100),
        doing,
        since: if guards { f.guard } else { f.t }.clamp(0, u16::MAX.into()) as u16,
        side: short(-if guards { f.guard_side } else { f.side } / 1000),
    }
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
