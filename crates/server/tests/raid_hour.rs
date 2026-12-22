//! The server tells the world when the next full hour begins, and players sign up for it.

mod common;

use common::*;
use ff_api::{PlayerCommand, Refusal, TeamId};
use ff_server::Options;
use std::time::Duration;

const HOUR: u32 = 500_000;

/// It is always half an hour before the full hour.
fn half_past() -> Duration {
    Duration::from_secs(u64::from(HOUR) * 3600 - 1800)
}

#[test]
fn two_teams_sign_up_and_a_restart_keeps_it() {
    let mut content = easy_content();
    content.balance.insert("raid_first_stage".into(), 1);
    content.balance.insert("raid_first_played_hours".into(), 0);
    let options = || Options { clock: half_past, ..open() };
    let mut s = Stage::with("raid-hour", Duration::ZERO, content);
    s.server.take();
    s.start(options());
    let (ada, eve) = (s.join("Ada", 0), s.join("Eve", 1));
    s.run(120);
    let known = |s: &Stage| s.server().game().world.raids().next_hour().map(|(hour, _)| hour);
    assert_eq!(known(&s), Some(HOUR));
    let sign_up = PlayerCommand::SignUp { hour: HOUR };
    s.act(ada, sign_up.clone());
    s.act(eve, sign_up.clone());
    assert_eq!(s.attempt(eve, PlayerCommand::SignUp { hour: HOUR + 1 }), Err(Refusal::Invalid {}));

    // The server is killed. What was agreed comes back out of the log.
    s.players.clear();
    s.server.take();
    s.start(options());
    s.run(120);
    assert_eq!(known(&s), Some(HOUR));
    assert!(s.server().game().world.raids().parts_locked(TeamId(0)));
    let ada = s.join("Ada", 0);
    assert_eq!(s.attempt(ada, sign_up), Err(Refusal::Busy {}));
    s.act(ada, PlayerCommand::CancelSignUp {});
}
