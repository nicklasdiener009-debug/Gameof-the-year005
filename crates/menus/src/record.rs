//! What the factory did in the last minutes, looked at every few seconds while the game runs:
//! the force it took and was given, and how often each machine was at work. Only what is in
//! sight is counted, and nothing of it is saved.

use crate::kit::{list, num, text_of};
use serde_json::Value;
use std::collections::{BTreeMap, BTreeSet, VecDeque};

/// Seconds between two looks.
pub const PACE: f64 = 5.0;
/// How many looks are kept: ten minutes.
pub const KEPT: usize = 120;

#[derive(Default)]
pub struct Record {
    pub at: f64,
    /// Force taken and given at each look, in kW, the newest last.
    pub force: VecDeque<(f32, f32)>,
    /// Of each machine that is switched on: whether it was at work, the newest last.
    machines: BTreeMap<u64, VecDeque<bool>>,
    /// What was earned at the last look; none before the first, so that an old game is quiet.
    earned: Option<BTreeSet<String>>,
}

impl Record {
    /// Takes in one look: the answer to `{"ask":"factory"}`.
    pub fn take(&mut self, factory: &Value) {
        if factory["each"].is_null() {
            return;
        }
        self.force.push_back((num(&factory["force_used_kw"]) as f32, num(&factory["force_given_kw"]) as f32));
        if self.force.len() > KEPT {
            self.force.pop_front();
        }
        let mut now = BTreeMap::new();
        for one in list(&factory["each"]) {
            let entity = num(&one[0]) as u64;
            let mut seen = self.machines.remove(&entity).unwrap_or_default();
            seen.push_back(one[1] == true);
            if seen.len() > KEPT {
                seen.pop_front();
            }
            now.insert(entity, seen);
        }
        // What is gone or switched off starts anew when it is back.
        self.machines = now;
    }

    /// Takes in the awards, as `{"ask":"notebook"}` gives them. Says which one is new.
    pub fn earn(&mut self, awards: &Value) -> Option<String> {
        if awards.is_null() {
            return None;
        }
        let done: BTreeSet<String> =
            list(awards).iter().filter(|a| a["have"] == a["need"]).map(|a| text_of(&a["id"]).to_owned()).collect();
        let new = self.earned.as_ref().and_then(|old| done.difference(old).next().cloned());
        self.earned = Some(done);
        new
    }

    /// The share of the looks at which these machines were at work, of 100.
    pub fn uptime(&self, entities: impl IntoIterator<Item = u64>) -> Option<u32> {
        let (mut working, mut all) = (0, 0);
        for seen in entities.into_iter().filter_map(|e| self.machines.get(&e)) {
            working += seen.iter().filter(|w| **w).count();
            all += seen.len();
        }
        (all > 0).then(|| (working * 100 / all) as u32)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn an_award_is_told_once_and_not_for_an_old_game() {
        let mut record = Record::default();
        let one = |have| json!([{"id": "a", "have": 1, "need": 1}, {"id": "b", "have": have, "need": 2}]);
        assert_eq!(record.earn(&one(1)), None, "what was there before is no news");
        assert_eq!(record.earn(&one(2)).as_deref(), Some("b"));
        assert_eq!(record.earn(&one(2)), None);
    }

    #[test]
    fn up_time_is_the_share_of_looks_at_work() {
        let mut record = Record::default();
        for working in [true, true, false, true] {
            record.take(&json!({"each": [[7, working], [8, false]], "force_used_kw": 3.0, "force_given_kw": 5.0}));
        }
        assert_eq!((record.uptime([7]), record.uptime([8]), record.uptime([7, 8])), (Some(75), Some(0), Some(37)));
        assert_eq!((record.uptime([9]), record.force.len()), (None, 4));
    }
}
