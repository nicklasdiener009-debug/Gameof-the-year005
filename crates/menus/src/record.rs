//! What the factory did in the last minutes, looked at every few seconds while the game runs:
//! the force it took and was given, and how often each machine was at work. Only what is in
//! sight is counted, and nothing of it is saved.

use crate::kit::{list, num};
use serde_json::Value;
use std::collections::{BTreeMap, VecDeque};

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
    fn up_time_is_the_share_of_looks_at_work() {
        let mut record = Record::default();
        for working in [true, true, false, true] {
            record.take(&json!({"each": [[7, working], [8, false]], "force_used_kw": 3.0, "force_given_kw": 5.0}));
        }
        assert_eq!((record.uptime([7]), record.uptime([8]), record.uptime([7, 8])), (Some(75), Some(0), Some(37)));
        assert_eq!((record.uptime([9]), record.force.len()), (None, 4));
    }
}
