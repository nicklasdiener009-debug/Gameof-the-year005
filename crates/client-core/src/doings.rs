//! What people do, kept until the moment at which it is drawn.

use ff_api::PlayerId;
use ff_base::STEPS_PER_TICK;
use ff_protocol::BodyNews;
use std::collections::{BTreeMap, VecDeque};

/// Kept for each player. More can't be under way: that would be two seconds.
const MOST_NEWS: usize = 40;

/// For each player what is drawn now, and what comes after it, with the step of each.
#[derive(Default)]
pub struct Doings(BTreeMap<PlayerId, VecDeque<(u64, BodyNews)>>);

impl Doings {
    pub fn clear(&mut self) {
        self.0.clear();
    }

    /// May come before the body itself.
    pub fn heard(&mut self, step: u64, news: BodyNews) {
        let all = self.0.entry(news.player).or_default();
        all.push_back((step, news));
        if all.len() > MOST_NEWS {
            all.pop_front();
        }
    }

    /// Forgets those of whom nothing was heard after `step`, unless `there` is a body.
    pub fn keep(&mut self, step: u64, there: impl Fn(PlayerId) -> bool) {
        self.0.retain(|player, all| there(*player) || all.back().is_some_and(|(at, _)| *at > step));
    }

    /// At the moment `now`, in steps, which never goes back. A body is drawn as soon as it is
    /// there, so the first news counts at once, too. Nothing ever began later than now.
    pub fn show(&mut self, player: PlayerId, now: f64) -> BodyNews {
        let Some(all) = self.0.get_mut(&player) else { return BodyNews::nothing(player) };
        while all.get(1).is_some_and(|(at, _)| *at as f64 <= now) {
            all.pop_front();
        }
        let news = all.front().map_or(BodyNews::nothing(player), |(_, news)| *news);
        BodyNews { since: news.since.min((now / STEPS_PER_TICK as f64) as u64), ..news }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use ff_protocol::Doing;

    fn news(player: u32, doing: Doing, since: u64) -> BodyNews {
        BodyNews { doing, since, ..BodyNews::nothing(PlayerId(player)) }
    }

    #[test]
    fn each_shows_at_its_moment() {
        let (mut d, ada) = (Doings::default(), PlayerId(1));
        assert_eq!(d.show(ada, 5.0), BodyNews::nothing(ada));
        let (builds, rests) = (news(1, Doing::Building {}, 100), news(1, Doing::Idle {}, 120));
        d.heard(300, builds);
        // Nothing else is known, so it shows early, but as if it began just now.
        assert_eq!(d.show(ada, 291.5), BodyNews { since: 97, ..builds });
        d.heard(360, rests);
        assert_eq!(d.show(ada, 359.9), builds);
        assert_eq!(d.show(ada, 360.0), rests);
        assert_eq!(d.show(ada, 9999.0), rests);
    }

    #[test]
    fn nothing_is_kept_for_ever() {
        let mut d = Doings::default();
        for step in 0..1000 {
            d.heard(step, news(1, Doing::Building {}, 0));
        }
        assert_eq!(d.0[&PlayerId(1)].len(), MOST_NEWS);
        d.heard(1000, news(2, Doing::Building {}, 0));
        d.keep(999, |_| false);
        assert!(d.0.keys().eq([&PlayerId(2)]));
        d.keep(1000, |player| player == PlayerId(2));
        assert_eq!(d.0.len(), 1);
        d.keep(1000, |_| false);
        assert!(d.0.is_empty());
    }
}
