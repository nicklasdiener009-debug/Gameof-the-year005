//! Raid hours in the world: two teams sign up, are bound, get their raids and what they bring.

mod common;

use common::*;
use ff_api::*;
use ff_base::{STEPS_PER_TICK, TICKS_PER_SECOND};
use ff_content::{Content, StageId};
use ff_world::World;

const HOUR: u32 = 500_000;
const SECOND: u32 = TICKS_PER_SECOND as u32;

/// Ada and Bea in team 0, Eve in team 1. A raid lasts a minute, sign-up closes ten seconds
/// before the hour, and everybody may raid from the start.
fn teams() -> (Game, [PlayerId; 3]) {
    teams_with(|_| {})
}
fn teams_with(change: impl FnOnce(&mut Content)) -> (Game, [PlayerId; 3]) {
    let mut c = easy_content(true);
    change(&mut c);
    for (id, value) in [
        ("raid_length_seconds", 60),
        ("raid_present_seconds", 30),
        ("raid_sign_up_closes_seconds", 10),
        ("raid_opens_within_seconds", 5),
        ("raid_first_stage", 1),
        ("raid_first_played_hours", 0),
        ("away_body_seconds", 5),
    ] {
        assert!(c.balance.insert(id.into(), value).is_some(), "{id} is not in the balance files");
    }
    let mut g = Game::new(c);
    let bea = g.join("Bea", 0);
    let eve = g.join("Eve", 1);
    let ada = g.me;
    seconds(&mut g, 1);
    g.w.take_events();
    (g, [ada, bea, eve])
}

fn server(w: &mut World, command: ServerCommand) -> Result<(), Refusal> {
    act(w, &Command::Server { command }).map(|_| ())
}
fn hour_ahead(g: &mut Game) {
    server(&mut g.w, ServerCommand::HourAhead { hour: HOUR, in_ticks: 20 * SECOND }).unwrap();
}
fn sign_up(g: &mut Game, player: PlayerId) -> Result<(), Refusal> {
    g.try_as(player, PlayerCommand::SignUp { hour: HOUR })
}
fn opens(raid: u64, team: u16, side: RaidSide) -> ServerCommand {
    ServerCommand::RaidOpens { raid, hour: HOUR, team: TeamId(team), side, raiders: 2 }
}
fn seconds(g: &mut Game, n: u32) {
    g.run(n * SECOND * STEPS_PER_TICK as u32);
}
/// What the teams were told since the last time.
fn told(g: &mut Game) -> Vec<(u16, Event)> {
    let team = |(audience, event)| match audience {
        Audience::Team { team } => Some((team.0, event)),
        _ => None,
    };
    g.w.take_events_with_audience().into_iter().filter_map(team).collect()
}
/// Both teams are bound and the hour has begun.
fn at_the_hour(g: &mut Game, [ada, bea, eve]: [PlayerId; 3]) {
    hour_ahead(g);
    [ada, bea, eve].into_iter().for_each(|p| sign_up(g, p).unwrap());
    seconds(g, 20);
    g.w.take_events();
}

const RAIDING: RaidSide = RaidSide::Raiding {};
const RAIDED: RaidSide = RaidSide::Raided {};

#[test]
fn two_teams_have_their_raid_hour() {
    let (mut g, [ada, bea, eve]) = teams();
    hour_ahead(&mut g);
    sign_up(&mut g, ada).unwrap();
    assert_eq!(told(&mut g), [(0, Event::SignedUp { hour: HOUR, agreed: 1, needed: 2 })]);
    assert_eq!(sign_up(&mut g, ada), Err(Refusal::Busy {}), "once is enough");
    sign_up(&mut g, bea).unwrap();
    assert_eq!(told(&mut g), [(0, Event::SignedUp { hour: HOUR, agreed: 2, needed: 2 })]);
    sign_up(&mut g, eve).unwrap();
    assert_eq!(told(&mut g), [(1, Event::SignedUp { hour: HOUR, agreed: 1, needed: 1 })]);

    seconds(&mut g, 11);
    let bound = Event::SignUpClosed { hour: HOUR, enough: true };
    assert_eq!(told(&mut g), [(0, bound.clone()), (1, bound)]);
    assert_eq!(server(&mut g.w, opens(1, 0, RAIDING)), Err(Refusal::Invalid {}), "the hour has not begun");

    // Team 0 raids somebody and is raided itself; team 1 only goes out.
    seconds(&mut g, 9);
    for (raid, team, side) in [(1, 0, RAIDING), (2, 0, RAIDED), (3, 1, RAIDING)] {
        server(&mut g.w, opens(raid, team, side)).unwrap();
        assert_eq!(g.w.take_events(), [Event::RaidStarted { raid, side }]);
        assert_eq!(server(&mut g.w, opens(raid, team, side)), Err(Refusal::Busy {}), "said twice");
    }
    seconds(&mut g, 59);
    assert_eq!(told(&mut g), []);
    seconds(&mut g, 1);
    let ended = |raid, counted| Event::RaidEnded { raid, counted };
    assert_eq!(told(&mut g), [(0, ended(1, true)), (0, ended(2, true)), (1, ended(3, true))]);
    let late = ServerCommand::RaidCloses { raid: 1, called_off: false };
    assert_eq!(server(&mut g.w, late), Err(Refusal::NoSuchThing {}), "it has ended by itself");
}

#[test]
fn only_enough_who_are_there_bind_a_team() {
    let (mut g, [ada, bea, eve]) = teams();
    assert_eq!(sign_up(&mut g, ada), Err(Refusal::Invalid {}), "no hour is ahead");
    hour_ahead(&mut g);
    assert_eq!(g.try_as(ada, PlayerCommand::SignUp { hour: HOUR + 1 }), Err(Refusal::Invalid {}));
    for player in [ada, bea, eve] {
        sign_up(&mut g, player).unwrap();
    }
    told(&mut g);
    // Bea goes, and Eve thinks better of it.
    g.w.apply(&leave(bea)).unwrap();
    g.try_as(eve, PlayerCommand::CancelSignUp {}).unwrap();
    assert_eq!(told(&mut g), [(1, Event::SignedUp { hour: HOUR, agreed: 0, needed: 1 })]);
    assert_eq!(g.try_as(eve, PlayerCommand::CancelSignUp {}), Err(Refusal::NoSuchThing {}));
    seconds(&mut g, 11);
    assert_eq!(told(&mut g), [(0, Event::SignUpClosed { hour: HOUR, enough: false })]);
    assert_eq!(sign_up(&mut g, eve), Err(Refusal::NotPossibleHere {}), "too late");
    seconds(&mut g, 9);
    assert_eq!(server(&mut g.w, opens(1, 0, RAIDING)), Err(Refusal::NotPossibleHere {}));
    assert_eq!(server(&mut g.w, opens(1, 5, RAIDING)), Err(Refusal::NoSuchThing {}), "no such team");
}

/// With the numbers of the game a new team can't raid yet.
#[test]
fn new_teams_are_left_alone() {
    let mut g = Game::new(real_content());
    server(&mut g.w, ServerCommand::HourAhead { hour: HOUR, in_ticks: 1000 * SECOND }).unwrap();
    let me = g.me;
    assert_eq!(sign_up(&mut g, me), Err(Refusal::NotUnlocked {}));
}

#[test]
fn nobody_is_found_or_the_lobby_is_silent() {
    let (mut g, all) = teams();
    at_the_hour(&mut g, all);
    server(&mut g.w, ServerCommand::NoRaid { team: TeamId(0), hour: HOUR }).unwrap();
    assert_eq!(told(&mut g), [(0, Event::NoRaid { hour: HOUR })]);
    let again = ServerCommand::NoRaid { team: TeamId(0), hour: HOUR };
    assert_eq!(server(&mut g.w, again), Err(Refusal::NotPossibleHere {}));
    seconds(&mut g, 6);
    assert_eq!(told(&mut g), [(1, Event::NoRaid { hour: HOUR })]);
    // The next hour can come.
    server(&mut g.w, ServerCommand::HourAhead { hour: HOUR + 1, in_ticks: 20 * SECOND }).unwrap();
}

#[test]
fn a_raid_that_is_called_off_counts_for_nothing() {
    let (mut g, all) = teams();
    at_the_hour(&mut g, all);
    server(&mut g.w, opens(1, 0, RAIDED)).unwrap();
    seconds(&mut g, 40);
    told(&mut g);
    server(&mut g.w, ServerCommand::RaidCloses { raid: 1, called_off: true }).unwrap();
    assert_eq!(told(&mut g), [(0, Event::RaidEnded { raid: 1, counted: false })]);
    assert!(!g.w.raids().is_raided(TeamId(0)));
}

/// A wall that is taken down and built again would be whole at once.
#[test]
fn walls_stay_as_they_are_during_a_raid() {
    let (mut g, all) = teams();
    g.conjure(&["plank", "peg", "rope", "iron_bar", "nail", "timber_beam", "iron_strap"]);
    let (x, z) = (g.pos().x, g.pos().z);
    let wall = g.place("timber_wall", x, z + 6000, 0);
    at_the_hour(&mut g, all);
    server(&mut g.w, opens(1, 0, RAIDED)).unwrap();
    assert_eq!(g.try_place("timber_wall", x, z - 6000, 0), Err(Refusal::Busy {}));
    assert_eq!(g.attempt(PlayerCommand::Remove { entity: wall }), Err(Refusal::Busy {}));
    let chest = g.place("chest", x + 5000, z, 0);
    let both = PlayerCommand::RemoveMany { entities: Marked::new(&[chest, wall]).unwrap() };
    assert_eq!(g.attempt(both), Err(Refusal::Busy {}));
    g.act(PlayerCommand::Remove { entity: chest }); // the factory goes on
    server(&mut g.w, ServerCommand::RaidCloses { raid: 1, called_off: false }).unwrap();
    g.place("timber_wall", x, z - 6000, 0);
    g.act(PlayerCommand::Remove { entity: wall });
    g.assert_balanced();
}

/// Nobody hides a key part from the raiders after signing up.
#[test]
fn key_parts_stay_where_they_are_after_signing_up() {
    let mut part = String::new();
    let (mut g, [ada, ..]) = teams_with(|c| {
        let bench = c.find_machine("shaping_bench").unwrap();
        let first = c.stages.iter().position(|s| s.order == 1).unwrap();
        let tier = &mut c.machines[usize::from(bench.0)].tiers[0];
        tier.stage = StageId(first as u16);
        let item = tier.key_part.unwrap();
        part = c.item(item).unwrap().id.clone();
    });
    g.conjure(&["plank", "iron_bar", "steel_frame", "iron_strap", "brick_panel", &part]);
    let (x, z) = (g.pos().x, g.pos().z);
    let [plain, better, whole] = [-5000, 0, 5000].map(|at| g.place("shaping_bench", x + at, z + 6000, 0));
    let item = g.item(&part);
    let put = |machine| PlayerCommand::PlacePart { machine, item };
    g.act(PlayerCommand::Upgrade { entity: better });
    g.act(PlayerCommand::Upgrade { entity: whole });
    g.act(put(whole));

    hour_ahead(&mut g);
    sign_up(&mut g, ada).unwrap();
    for refused in [PlayerCommand::Upgrade { entity: plain }, put(better), PlayerCommand::Remove { entity: whole }] {
        assert_eq!(g.attempt(refused), Err(Refusal::Busy {}));
    }
    let all = PlayerCommand::RemoveMany { entities: Marked::new(&[plain, whole]).unwrap() };
    assert_eq!(g.attempt(all), Err(Refusal::Busy {}));
    g.act(PlayerCommand::Remove { entity: plain }); // there is no part in it, nor a place for one
    g.act(PlayerCommand::CancelSignUp {});
    g.act(put(better));
    g.act(PlayerCommand::Remove { entity: whole });
    g.assert_balanced();
}

/// Leaving the game doesn't save anybody from the raiders.
#[test]
fn bodies_stay_during_a_raid() {
    let (mut g, all) = teams();
    let [_, bea, eve] = all;
    at_the_hour(&mut g, all);
    server(&mut g.w, opens(1, 0, RAIDED)).unwrap();
    [bea, eve].into_iter().for_each(|p| assert!(g.w.apply(&leave(p)).is_ok()));
    let stands = |g: &Game, player| g.w.bodies().any(|(id, _)| id == player);
    seconds(&mut g, 6);
    assert!(stands(&g, bea) && !stands(&g, eve), "only team 0 is raided");
    seconds(&mut g, 55);
    assert!(!stands(&g, bea), "the raid is over");
}

/// Agreeing, being counted and then leaving before the hour doesn't help either.
#[test]
fn bodies_stay_from_the_end_of_sign_up() {
    let (mut g, [ada, bea, _]) = teams();
    hour_ahead(&mut g);
    [ada, bea].into_iter().for_each(|p| sign_up(&mut g, p).unwrap());
    seconds(&mut g, 11);
    g.w.apply(&leave(bea)).unwrap();
    let stands = |g: &Game| g.w.bodies().any(|(id, _)| id == bea);
    seconds(&mut g, 9);
    assert!(stands(&g), "bound, and longer away than bodies usually stay");
    seconds(&mut g, 6);
    assert!(!stands(&g), "no raid came");
}

/// A world that is saved and loaded at any moment goes on like one that never stopped.
#[test]
fn a_raid_hour_lives_through_saves() {
    let script = |w: &mut World, second: u32, [ada, bea, eve]: [PlayerId; 3]| {
        let hour_ahead = ServerCommand::HourAhead { hour: HOUR, in_ticks: 20 * SECOND };
        let sign_up = |player| Command::Player { player, command: PlayerCommand::SignUp { hour: HOUR } };
        let server = |command| Command::Server { command };
        let commands = match second {
            1 => vec![server(hour_ahead)],
            2 => vec![sign_up(ada), sign_up(eve)],
            4 => vec![sign_up(bea)],
            22 => vec![server(opens(1, 0, RAIDING)), server(opens(2, 1, RAIDED))],
            30 => vec![leave(eve)],
            60 => vec![server(ServerCommand::RaidCloses { raid: 2, called_off: false })],
            _ => vec![],
        };
        for command in commands {
            w.apply(&command).unwrap_or_else(|e| panic!("{command:?}: {e:?}"));
        }
        (0..SECOND * STEPS_PER_TICK as u32).for_each(|_| w.advance());
    };
    let (g, all) = teams();
    let mut worlds = [g.w.clone(), g.w];
    for second in 0..90 {
        for w in &mut worlds {
            script(w, second, all);
        }
        worlds[1] = loaded(&worlds[1], &worlds[1].sections()).unwrap();
        assert!(worlds[0].sections() == worlds[1].sections(), "second {second}");
    }
    assert!(!worlds[0].raids().is_raided(TeamId(1)));
}

/// Raids of teams that this world doesn't know.
#[test]
fn forged_saves_are_refused() {
    let (mut g, all) = teams();
    at_the_hour(&mut g, all);
    let raids = g.w.sections().into_iter().find(|s| s.id == 9).unwrap();
    let mut other = world((*g.w.content().clone()).clone());
    other.apply(&started(1)).unwrap();
    let mut forged = other.sections();
    assert!(loaded(&other, &forged).is_ok());
    *forged.iter_mut().find(|s| s.id == 9).unwrap() = raids;
    assert!(loaded(&other, &forged).is_err());
}
