//! One site, computed along with the server by the same code.
//!
//! It holds the site twice. `sure` is where the server has confirmed it with a hash.
//! `shown` runs on to the moment that is drawn. When a change turns out to be older than
//! that moment, `shown` starts again from `sure`: so news that come late are never wrong,
//! and nothing has to wait for them.

use ff_api::{SiteChange, SiteId};
use ff_base::{Reader, StateHash, TICKS_PER_SECOND};
use ff_content::Content;
use ff_factory::Factory;
use ff_protocol::{Blob, SnapshotParts};
use std::collections::VecDeque;

/// The copy is not what the server has, or can't be made.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Differs;

/// A copy that is a minute behind is not computed up to now: a server that lies about the
/// time could keep us busy for ever. A new snapshot is quicker.
const MOST_BEHIND: u64 = 60 * TICKS_PER_SECOND;
/// So many changes never wait for one hash, which comes every second.
const MOST_CHANGES: usize = 100_000;

struct Copy {
    sure: Factory,
    sure_tick: u64,
    /// Changes after `sure`, oldest first, each with the last tick that ran before it.
    later: VecDeque<(u64, SiteChange)>,
    shown: Factory,
    shown_tick: u64,
    /// How many of `later` are in `shown`.
    used: usize,
}

pub struct Mirror {
    site: SiteId,
    parts: SnapshotParts,
    /// Changes since the first part of a snapshot that is still arriving.
    waiting: Option<Vec<(u64, SiteChange)>>,
    copy: Option<Copy>,
    /// The copy turned out wrong. It stands still, and costs nothing, until a new one is here.
    wrong: bool,
    /// The newest tick that was compared.
    compared: u64,
    /// The hash of a tick that is not drawn yet. Comparing it now would bring the copy
    /// ahead of everything else that is drawn.
    early: Option<(u64, StateHash)>,
    /// Hashes that were equal, for tests and measurements.
    pub confirmed: u64,
}

impl Mirror {
    pub fn new(site: SiteId) -> Self {
        Self {
            site,
            parts: SnapshotParts::default(),
            waiting: None,
            copy: None,
            wrong: false,
            compared: 0,
            early: None,
            confirmed: 0,
        }
    }

    /// The site as it is drawn, and its tick.
    pub fn shown(&self) -> Option<(&Factory, u64)> {
        self.copy.as_ref().map(|c| (&c.shown, c.shown_tick))
    }

    pub fn part(&mut self, content: &Content, tick: u64, part: u16, parts: u16, bytes: Blob) -> Result<(), Differs> {
        if part == 0 {
            self.waiting = Some(vec![]);
        }
        let Some(bytes) = self.parts.add(tick, part, parts, bytes).map_err(|_| Differs)? else { return Ok(()) };
        let mut sure = Factory::new(content, self.site.0.saturating_add(1));
        let mut r = Reader::new(&bytes);
        sure.read_site(content, self.site, &mut r).and_then(|()| r.end()).map_err(|_| Differs)?;
        let later = self.waiting.take().unwrap_or_default().into();
        let shown = sure.clone();
        self.copy = Some(Copy { sure, sure_tick: tick, later, shown, shown_tick: tick, used: 0 });
        (self.wrong, self.compared, self.early) = (false, 0, None);
        Ok(())
    }

    pub fn changes(&mut self, list: Vec<(u64, SiteChange)>) -> Result<(), Differs> {
        if let Some(waiting) = &mut self.waiting {
            // The old copy, if there is one, stands still until the new one is complete.
            if waiting.len() < MOST_CHANGES {
                waiting.extend(list);
            } else {
                // The new copy will differ, and is asked for once more.
                waiting.clear();
            }
        } else if let Some(copy) = self.copy.as_mut().filter(|_| !self.wrong) {
            copy.later.extend(list);
            self.wrong = copy.later.len() > MOST_CHANGES;
        }
        self.judge(Ok(()))
    }

    /// Once wrong, it stays wrong until a new snapshot is complete.
    fn judge(&mut self, good: Result<(), Differs>) -> Result<(), Differs> {
        self.wrong |= good.is_err();
        if self.wrong && self.waiting.is_none() {
            return Err(Differs);
        }
        Ok(())
    }

    /// Compares with the server. All changes up to there have arrived before.
    pub fn hash(&mut self, content: &Content, tick: u64, hash: StateHash) -> Result<(), Differs> {
        if let Some((tick, hash)) = self.early.take() {
            self.compare(content, tick, hash)?;
        }
        let shown = self.shown().map_or(tick, |(_, shown)| shown);
        if (shown + 1..=shown + TICKS_PER_SECOND).contains(&tick) {
            self.early = Some((tick, hash));
            return self.judge(Ok(()));
        }
        self.compare(content, tick, hash)
    }

    fn compare(&mut self, content: &Content, tick: u64, hash: StateHash) -> Result<(), Differs> {
        if self.wrong {
            return self.judge(Ok(()));
        }
        let (site, Some(copy), None) = (self.site, &mut self.copy, &self.waiting) else { return Ok(()) };
        // An honest server counts up. Comparing costs something each time.
        if tick <= self.compared {
            return Ok(());
        }
        self.compared = tick;
        let good = copy.confirm(content, site, tick).and_then(|()| {
            let mut bytes = Vec::new();
            copy.sure.write_site(site, &mut bytes);
            (StateHash::of(&bytes) == hash).then_some(()).ok_or(Differs)
        });
        self.confirmed += u64::from(good.is_ok());
        self.judge(good)
    }

    /// Computes up to `tick`, the one to be drawn.
    pub fn show(&mut self, content: &Content, tick: u64) -> Result<(), Differs> {
        let good = match (&mut self.copy, &self.waiting) {
            (Some(copy), None) if !self.wrong => copy.show(content, self.site, tick),
            _ => Ok(()),
        };
        self.judge(good)?;
        let shown = self.shown().map_or(0, |(_, shown)| shown);
        match self.early.take_if(|(tick, _)| *tick <= shown) {
            Some((tick, hash)) => self.compare(content, tick, hash),
            None => Ok(()),
        }
    }
}

impl Copy {
    fn confirm(&mut self, content: &Content, site: SiteId, tick: u64) -> Result<(), Differs> {
        if tick.saturating_sub(self.sure_tick) > MOST_BEHIND {
            return Err(Differs);
        }
        // What was changed after the last tick is not in the hash, but may be here already.
        while self.sure_tick < tick {
            while let Some((_, change)) = self.later.pop_front_if(|(at, _)| *at <= self.sure_tick) {
                self.sure.change(content, site, &change).map_err(|_| Differs)?;
                match self.used.checked_sub(1) {
                    Some(used) => self.used = used,
                    // `sure` is ahead of `shown`.
                    None => self.shown_tick = u64::MAX,
                }
            }
            self.sure.tick_site(content, site);
            self.sure_tick += 1;
        }
        if self.shown_tick == u64::MAX {
            self.start_again();
        }
        Ok(())
    }

    fn start_again(&mut self) {
        self.shown = self.sure.clone();
        self.shown_tick = self.sure_tick;
        self.used = 0;
    }

    fn show(&mut self, content: &Content, site: SiteId, tick: u64) -> Result<(), Differs> {
        if self.later.get(self.used).is_some_and(|(at, _)| *at < self.shown_tick) {
            self.start_again();
        }
        // After a long pause of the game, `sure` has been brought up to date already.
        // Until then the drawing stays where it is: news is ahead of it.
        if self.sure_tick > self.shown_tick && self.sure_tick <= tick {
            self.start_again();
        }
        if tick.saturating_sub(self.shown_tick) > MOST_BEHIND {
            return Err(Differs);
        }
        loop {
            while let Some((_, change)) = self.later.get(self.used).filter(|(at, _)| *at <= self.shown_tick) {
                self.shown.change(content, site, change).map_err(|_| Differs)?;
                self.used += 1;
            }
            if self.shown_tick >= tick {
                return Ok(());
            }
            self.shown.tick_site(content, site);
            self.shown_tick += 1;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use ff_api::SiteId;

    fn hash_at(content: &Content, tick: u64) -> StateHash {
        let mut factory = Factory::new(content, 1);
        (0..tick).for_each(|_| factory.tick_site(content, SiteId(0)));
        bytes_hash(&factory)
    }

    fn bytes_hash(factory: &Factory) -> StateHash {
        let mut bytes = vec![];
        factory.write_site(SiteId(0), &mut bytes);
        StateHash::of(&bytes)
    }

    fn mirror(content: &Content) -> Mirror {
        let mut bytes = vec![];
        Factory::new(content, 1).write_site(SiteId(0), &mut bytes);
        let mut m = Mirror::new(SiteId(0));
        m.part(content, 0, 0, 1, Blob(bytes)).unwrap();
        m
    }

    /// The game stood still for longer than a copy may be behind, but the hashes came.
    #[test]
    fn a_long_pause_is_no_difference() {
        let content = crate::content().unwrap();
        let mut m = mirror(&content);
        for second in 1..=70 {
            m.hash(&content, second * 20, hash_at(&content, second * 20)).unwrap();
        }
        m.show(&content, 1400).unwrap();
        assert_eq!((m.confirmed, m.shown().unwrap().1), (70, 1400));
    }

    /// On a quick line the hash of a tick is there before the tick is drawn.
    #[test]
    fn a_hash_that_comes_early_waits() {
        let content = crate::content().unwrap();
        let mut m = mirror(&content);
        m.show(&content, 18).unwrap();
        m.hash(&content, 20, hash_at(&content, 20)).unwrap();
        m.show(&content, 19).unwrap();
        assert_eq!((m.confirmed, m.shown().unwrap().1), (0, 19));
        m.show(&content, 20).unwrap();
        assert_eq!((m.confirmed, m.shown().unwrap().1), (1, 20));
        m.hash(&content, 40, hash_at(&content, 40)).unwrap();
        // Built between that tick and the next.
        let chest = SiteChange::AddMachine {
            entity: ff_api::EntityId(1),
            team: ff_api::TeamId(0),
            kind: content.find_machine("chest").unwrap(),
            deposit: None,
        };
        m.changes(vec![(40, chest)]).unwrap();
        m.show(&content, 41).unwrap();
        assert_eq!((m.confirmed, m.shown().unwrap().1), (2, 41));
        m.hash(&content, 60, StateHash::of(&[])).unwrap();
        assert_eq!(m.show(&content, 60), Err(Differs));
    }

    #[test]
    fn a_wrong_copy_costs_nothing_until_the_next() {
        let content = crate::content().unwrap();
        let mut m = mirror(&content);
        assert_eq!(m.hash(&content, 1200, StateHash::of(&[])), Err(Differs));
        let at = m.copy.as_ref().unwrap().sure_tick;
        for n in 2..100 {
            assert_eq!(m.hash(&content, n * 1200, StateHash::of(&[])), Err(Differs));
        }
        assert_eq!(m.copy.as_ref().unwrap().sure_tick, at);
        let mut bytes = vec![];
        Factory::new(&content, 1).write_site(SiteId(0), &mut bytes);
        m.part(&content, 0, 0, 1, Blob(bytes)).unwrap();
        m.hash(&content, 20, hash_at(&content, 20)).unwrap();
    }
}
