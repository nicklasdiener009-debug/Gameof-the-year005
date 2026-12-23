//! What people do, kept until the moment at which it is drawn.

use ff_api::PlayerId;
use ff_base::STEPS_PER_TICK;
use ff_content::{Content, ItemId};
use ff_protocol::BodyNews;
use std::collections::{BTreeMap, VecDeque};

/// Kept for each player. More can't be under way: that would be two seconds.
const MOST_NEWS: usize = 40;
/// Kept of so many players. No server has that many at once.
const MOST_PLAYERS: usize = 1024;

/// For each player what is drawn now, and what comes after it, with the step of each.
#[derive(Default)]
pub struct Doings(BTreeMap<PlayerId, VecDeque<(u64, BodyNews)>>);

impl Doings {
    pub fn clear(&mut self) {
        self.0.clear();
    }

    /// May come before the body itself.
    pub fn heard(&mut self, step: u64, mut news: BodyNews, content: &Content) {
        if self.0.len() >= MOST_PLAYERS && !self.0.contains_key(&news.player) {
            return;
        }
        // The engine looks these up in its tables.
        let known = |item: &ItemId| content.item(*item).is_some();
        news.in_hand = news.in_hand.filter(known);
        news.worn.0 = news.worn.0.map(|item| item.filter(known));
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
        let (mut d, ada, content) = (Doings::default(), PlayerId(1), crate::content().unwrap());
        assert_eq!(d.show(ada, 5.0), BodyNews::nothing(ada));
        let (builds, rests) = (news(1, Doing::Building {}, 100), news(1, Doing::Idle {}, 120));
        d.heard(300, builds, &content);
        // Nothing else is known, so it shows early, but as if it began just now.
        assert_eq!(d.show(ada, 291.5), BodyNews { since: 97, ..builds });
        d.heard(360, rests, &content);
        assert_eq!(d.show(ada, 359.9), builds);
        assert_eq!(d.show(ada, 360.0), rests);
        assert_eq!(d.show(ada, 9999.0), rests);
    }

    #[test]
    fn nothing_is_kept_for_ever() {
        let (mut d, content) = (Doings::default(), crate::content().unwrap());
        for step in 0..1000 {
            d.heard(step, news(1, Doing::Building {}, 0), &content);
        }
        assert_eq!(d.0[&PlayerId(1)].len(), MOST_NEWS);
        d.heard(1000, news(2, Doing::Building {}, 0), &content);
        d.keep(999, |_| false);
        assert!(d.0.keys().eq([&PlayerId(2)]));
        d.keep(1000, |player| player == PlayerId(2));
        assert_eq!(d.0.len(), 1);
        d.keep(1000, |_| false);
        assert!(d.0.is_empty());
    }

    #[test]
    fn a_lying_server_does_not_grow_it() {
        let (mut d, content) = (Doings::default(), crate::content().unwrap());
        let strange = Some(ItemId(u16::MAX));
        let lie = BodyNews { in_hand: strange, worn: ff_protocol::Worn([strange; 7]), ..news(1, Doing::Idle {}, 0) };
        d.heard(1, lie, &content);
        assert_eq!(d.show(PlayerId(1), 5.0), BodyNews { since: 0, ..BodyNews::nothing(PlayerId(1)) });
        for player in 2..3000 {
            d.heard(1, news(player, Doing::Building {}, 0), &content);
        }
        assert_eq!(d.0.len(), MOST_PLAYERS);
    }
}
