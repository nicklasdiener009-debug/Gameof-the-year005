//! What a team can earn. Each is counted from what never goes back down, so that nothing that
//! was earned is lost again and nothing has to be saved for it.

use crate::Screens;
use serde_json::{json, Value};

#[derive(Clone, Copy)]
enum Counts {
    Unlocks,
    /// The stage the team has reached, 1 the first.
    Stage,
    ClockParts,
    Finished,
}

const AWARDS: [(&str, Counts, u32); 10] = [
    ("first_unlock", Counts::Unlocks, 1),
    ("ten_unlocks", Counts::Unlocks, 10),
    ("thirty_unlocks", Counts::Unlocks, 30),
    ("stage_two", Counts::Stage, 2),
    ("stage_three", Counts::Stage, 3),
    ("stage_four", Counts::Stage, 4),
    ("stage_five", Counts::Stage, 5),
    ("clock_first", Counts::ClockParts, 1),
    ("clock_all", Counts::ClockParts, 5),
    ("finished", Counts::Finished, 1),
];

impl Screens {
    pub(crate) fn awards(&self) -> Value {
        let have = |what| match what {
            Counts::Unlocks => self.game.unlocked.len() as u32,
            Counts::Stage => self
                .all
                .stages
                .get(&self.game.stage)
                .map_or(0, |s| self.all.stages.values().filter(|o| o.order <= s.order).count() as u32),
            Counts::ClockParts => self.game.great_clock.into(),
            Counts::Finished => self.game.finished.into(),
        };
        AWARDS.iter().map(|&(id, what, need)| json!({"id": id, "have": have(what).min(need), "need": need})).collect()
    }
}

#[cfg(test)]
mod tests {
    use crate::{Catalogue, Game, Screens};
    use serde_json::json;
    use std::path::Path;

    #[test]
    fn a_stage_and_its_unlocks_earn_awards() {
        let content = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content");
        let game: Game = serde_json::from_value(json!({"stage": "walls", "unlocked": ["first_camp"]})).unwrap();
        let screens = Screens::new(Catalogue::load(&content, "en").unwrap(), game);
        let awards = screens.awards();
        let done: Vec<&str> = awards
            .as_array()
            .unwrap()
            .iter()
            .filter(|a| a["have"] == a["need"])
            .map(|a| a["id"].as_str().unwrap())
            .collect();
        assert_eq!(done, ["first_unlock", "stage_two"]);
    }
}
