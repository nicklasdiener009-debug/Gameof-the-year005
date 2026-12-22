//! What the areas of the simulation share: ids, commands, events, changes to sites.
//! Owner: simulation core. A change here is announced to every area.

mod command;
mod event;
mod site;
mod space;

pub use command::{BuildKind, Command, PlayerCommand, RaidSide, Refusal, ServerCommand};
pub use event::{Audience, Event};
pub use site::{Deposit, PortRef, SiteChange, Stack};
pub use space::{Box3, Ground, Solids};

ff_base::id! {
    /// A player of this world. Given out by the world, never by a client.
    PlayerId(u32);
    TeamId(u16);
    /// An ore place with the factory around it. Sites are computed apart from each other.
    SiteId(u16);
    /// Anything built: machine, belt, shaft, wall. Never used twice in a world.
    EntityId(u32);
    /// A place in the ground where something can be extracted.
    DepositId(u16);
}

#[cfg(test)]
mod tests {
    use super::*;
    use ff_base::{Bad, Pos, Wire};
    use ff_content::*;

    /// One of each player command, as bytes. These bytes are in every log ever written:
    /// a change here means a new version of the action log.
    #[test]
    fn golden_commands() {
        let port = |e, p| PortRef { entity: EntityId(e), port: p };
        let cases: Vec<(PlayerCommand, &[u8])> = vec![
            (
                PlayerCommand::Move { right: -1, forward: 127, turn: 300, jump: true, sprint: false },
                &[1, 1, 254, 1, 172, 2, 1, 0],
            ),
            (
                PlayerCommand::Place {
                    kind: BuildKind::Machine { id: MachineId(3) },
                    pos: Pos::new(1, -1, 2),
                    turn: 3,
                },
                &[2, 1, 3, 2, 1, 4, 3],
            ),
            (
                PlayerCommand::PlaceLine {
                    kind: TransportId(1),
                    from: port(5, 0),
                    to: port(6, 2),
                    via: vec![Pos::new(0, 0, 0)],
                },
                &[3, 1, 5, 0, 6, 2, 1, 0, 0, 0],
            ),
            (PlayerCommand::Remove { entity: EntityId(200) }, &[4, 200, 1]),
            (PlayerCommand::SetRecipe { entity: EntityId(1), recipe: Some(RecipeId(9)) }, &[5, 1, 1, 9]),
            (PlayerCommand::SetSwitch { entity: EntityId(1), on: false }, &[6, 1, 0]),
            (PlayerCommand::Take { entity: EntityId(1), item: ItemId(2), amount: 3 }, &[7, 1, 2, 3]),
            (PlayerCommand::Put { entity: EntityId(1), item: ItemId(2), amount: 3 }, &[8, 1, 2, 3]),
            (PlayerCommand::Mine { deposit: DepositId(4) }, &[9, 4]),
            (PlayerCommand::CraftByHand { recipe: RecipeId(4), times: 5 }, &[10, 4, 5]),
            (PlayerCommand::BuyUnlock { unlock: UnlockId(7) }, &[11, 7]),
            (PlayerCommand::SignUp { hour: 300 }, &[20, 172, 2]),
            (PlayerCommand::CancelSignUp {}, &[21]),
            (PlayerCommand::Damage { structure: EntityId(5) }, &[22, 5]),
            (PlayerCommand::Steal { machine: EntityId(5) }, &[23, 5]),
            (PlayerCommand::DropPart {}, &[24]),
            (PlayerCommand::PickUpPart {}, &[25]),
            (PlayerCommand::PlacePart { machine: EntityId(5), item: ItemId(6) }, &[26, 5, 6]),
            (PlayerCommand::Cross { raid: 9 }, &[27, 9]),
            (PlayerCommand::Exit {}, &[28]),
        ];
        for (command, bytes) in cases {
            assert_eq!(command.to_bytes(), bytes, "{command:?}");
            assert_eq!(PlayerCommand::from_bytes(bytes), Ok(command));
        }
        let join = Command::Server { command: ServerCommand::Join { name: "Al".into(), team: TeamId(1) } };
        assert_eq!(join.to_bytes(), [2, 2, 2, 65, 108, 1]);
        assert_eq!(PlayerCommand::from_bytes(&[99]), Err(Bad::Value));
    }

    /// The same for what the server says about raids, and for what clients hear of them.
    #[test]
    fn golden_raids() {
        let (raid, team, raiders) = (9, TeamId(1), 4);
        let commands: Vec<(ServerCommand, &[u8])> = vec![
            (ServerCommand::HourAhead { hour: 7, in_ticks: 300 }, &[10, 7, 172, 2]),
            (
                ServerCommand::RaidOpens { raid, hour: 7, team, side: RaidSide::Raided {}, raiders },
                &[11, 9, 7, 1, 2, 4],
            ),
            (ServerCommand::NoRaid { team, hour: 7 }, &[12, 1, 7]),
            (ServerCommand::RaidCloses { raid, called_off: true }, &[13, 9, 1]),
        ];
        for (command, bytes) in commands {
            assert_eq!(command.to_bytes(), bytes, "{command:?}");
            assert_eq!(ServerCommand::from_bytes(bytes), Ok(command));
        }
        let (machine, structure, item) = (EntityId(5), EntityId(5), ItemId(6));
        let events: Vec<(Event, &[u8])> = vec![
            (Event::SignedUp { hour: 7, agreed: 1, needed: 2 }, &[20, 7, 1, 2]),
            (Event::SignUpClosed { hour: 7, enough: true }, &[21, 7, 1]),
            (Event::NoRaid { hour: 7 }, &[22, 7]),
            (Event::RaidStarted { raid, side: RaidSide::Raiding {} }, &[23, 9, 1]),
            (Event::RaidEnded { raid, counted: true }, &[24, 9, 1]),
            (Event::WallAttacked { structure }, &[25, 5]),
            (Event::WallBroken { structure }, &[26, 5]),
            (Event::PartStolen { machine, item }, &[27, 5, 6]),
            (Event::PartDropped { pos: Pos::new(1, -1, 2) }, &[28, 2, 1, 4]),
            (Event::PartBack { machine }, &[29, 5]),
            (Event::PartLost { machine, item }, &[30, 5, 6]),
        ];
        for (event, bytes) in events {
            assert_eq!(event.to_bytes(), bytes, "{event:?}");
            assert_eq!(Event::from_bytes(bytes), Ok(event));
        }
    }

    #[test]
    fn boxes() {
        let a = Box3::standing(Pos::new(0, 0, 0), Pos::new(1001, 10, 3000), 1);
        assert_eq!((a.low, a.high), (Pos::new(-1500, 0, -500), Pos::new(1500, 10, 501)));
        let beside = Box3::standing(Pos::new(3000, 0, 0), Pos::new(3000, 10, 10), 0);
        assert!(!a.overlaps(&beside) && a.overlaps(&a));
        assert_eq!((a.distance(Pos::new(0, 5, 0)), a.distance(Pos::new(1504, 13, 0))), (0, 5));
    }
}
