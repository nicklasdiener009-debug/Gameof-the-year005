//! What the areas of the simulation share: ids, commands, events, changes to sites.
//! Owner: simulation core. A change here is announced to every area.

mod command;
mod event;
mod site;
mod space;

pub use command::{BuildKind, Command, PlayerCommand, Refusal, ServerCommand};
pub use event::{Audience, Event};
pub use site::{Deposit, PortRef, RouteStop, SiteChange, Stack};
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
            (PlayerCommand::GiveForUnlock { unlock: UnlockId(7), item: ItemId(2), amount: 200 }, &[11, 7, 2, 200, 1]),
            (PlayerCommand::GiveForStage { item: ItemId(2), amount: 3 }, &[12, 2, 3]),
            (PlayerCommand::Sell { market: EntityId(1), item: ItemId(2), amount: 3 }, &[13, 1, 2, 3]),
            (PlayerCommand::Buy { market: EntityId(1), item: ItemId(2), amount: 3 }, &[14, 1, 2, 3]),
            (PlayerCommand::Mount { entity: EntityId(200) }, &[30, 200, 1]),
            (PlayerCommand::Dismount {}, &[31]),
            (
                PlayerCommand::SetRoute {
                    route: Some(EntityId(7)),
                    stops: vec![
                        RouteStop {
                            yard: EntityId(5),
                            load: true,
                            only: Some(ItemId(2)),
                            via: vec![Pos::new(1, 0, -1)],
                        },
                        RouteStop { yard: EntityId(6), load: false, only: None, via: vec![] },
                    ],
                },
                &[32, 1, 7, 2, 5, 1, 1, 2, 1, 2, 0, 1, 6, 0, 0, 0],
            ),
            (PlayerCommand::AssignCart { route: EntityId(7), kind: TransportId(3) }, &[33, 7, 3]),
            (
                PlayerCommand::Place {
                    kind: BuildKind::Vehicle { id: TransportId(3) },
                    pos: Pos::new(1, -1, 2),
                    turn: 3,
                },
                &[2, 4, 3, 2, 1, 4, 3],
            ),
        ];
        for (command, bytes) in cases {
            assert_eq!(command.to_bytes(), bytes, "{command:?}");
            assert_eq!(PlayerCommand::from_bytes(bytes), Ok(command));
        }
        let join = Command::Server { command: ServerCommand::Join { name: "Al".into(), team: TeamId(1) } };
        assert_eq!(join.to_bytes(), [2, 2, 2, 65, 108, 1]);
        assert_eq!(PlayerCommand::from_bytes(&[99]), Err(Bad::Value));
    }

    #[test]
    fn golden_events() {
        let cases = [
            (Event::Unlocked { unlock: UnlockId(7) }, vec![7, 7]),
            (Event::StageReached { stage: StageId(2) }, vec![8, 2]),
            (Event::Finished {}, vec![9]),
            (Event::HorseDown { entity: EntityId(200), thrown: Some(PlayerId(4)) }, vec![40, 200, 1, 1, 4]),
            (Event::HorseUp { entity: EntityId(200) }, vec![41, 200, 1]),
        ];
        for (event, bytes) in cases {
            assert_eq!(event.to_bytes(), bytes, "{event:?}");
            assert_eq!(Event::from_bytes(&bytes), Ok(event));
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
