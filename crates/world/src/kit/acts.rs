//! What gear does at a moment of a fight or of work: the acts of components, reactions and habits. Package A of
//! docs/plan/GEAR.md.

use super::World;
use ff_api::{CraftSign, GearSign, PlayerId};
use ff_base::{wire_struct, STEPS_PER_SECOND};
use ff_content::{Act, When};

wire_struct! {
    /// Something that lasts for a time, on whoever has it in their `Kit`.
    #[derive(Copy)]
    pub struct Under {
        /// As `ff_content::DOES` counts.
        pub does: u8,
        pub amount: u32,
        pub until: u64,
    }
}

impl World {
    /// Everything of this player's gear that acts at this moment and doesn't rest.
    pub(super) fn act(&mut self, id: PlayerId, when: When, other: Option<PlayerId>, harm: u32) {
        let Some(sum) = self.fights.sum(id) else { return };
        let acts: Vec<Act> = sum.acts.iter().map(|(_, a)| *a).filter(|a| a.when == when).collect();
        let step = self.step;
        for a in acts {
            let key = (when as u8, a.does as u8);
            if self.fights.kit(id).and_then(|k| k.rests.get(&key)).is_some_and(|until| *until > step) {
                continue;
            }
            if self.do_act(id, a, other, harm) {
                if a.rest_s > 0 {
                    let until = step + u64::from(a.rest_s.min(3600)) * STEPS_PER_SECOND;
                    self.fights.kit_mut(id).rests.insert(key, until);
                }
                let sign = CraftSign::Acted { reaction: 0, does: a.does as u8 };
                self.gear_sign(None, id, GearSign::Craft { sign });
            }
        }
    }

    /// Whether it did anything. Nothing does yet: package A fills this in, one arm for each of `Does`.
    fn do_act(&mut self, _id: PlayerId, _act: Act, _other: Option<PlayerId>, _harm: u32) -> bool {
        false
    }

    /// What lasts for a time ends.
    pub(super) fn acts_step(&mut self) {
        let step = self.step;
        for kit in self.fights.kits.of.values_mut() {
            kit.under.retain(|u| u.until > step);
            kit.rests.retain(|_, until| *until > step);
        }
    }
}
