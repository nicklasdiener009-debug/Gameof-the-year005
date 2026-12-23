use crate::state::LONGEST_RAID;
use ff_base::TICKS_PER_SECOND;
use ff_content::Content;

/// The numbers for raids, from the balance files. Times are in ticks.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Rules {
    pub length: u64,
    pub sign_up_closes: u64,
    /// How long after the full hour a raid may still open.
    pub opens_within: u64,
    pub agree_pct: u64,
    pub agree_least: u64,
    pub active_days: u64,
    pub first_stage: u64,
    pub first_played_hours: u64,
    pub suffered_per_day: u64,
    /// Being there this long makes a raid hour count, and staying away longer has a price.
    pub present: u64,
    pub absent_ban_hours: u64,

    /// Being away this long counts as going out.
    pub leave_counts: u64,
    pub leave_bonus_pct: u64,
    pub leave_bonus_days: u64,
    /// Of the bonus, with half of the team out there. All of it needs everybody.
    pub half_out_pct: u64,
    /// What somebody counts who went out but never touched the other base.
    pub only_outside_pct: u64,
    /// Blows against walls after which somebody has really attacked the base.
    pub base_blows: u64,
    pub leave_bonus_tier: u64,

    pub cross_wait: u64,
    pub no_cross_after_hit: u64,
    /// A dead defender comes back after this time.
    pub defender_out: u64,
    pub body_stays: u64,

    pub steal_tier: u64,
    /// How long a wall has to be left alone before its owner can mend it.
    pub mend_quiet: u64,
    pub parts_per_day: u64,
    pub pull: u64,
    pub pull_least_pct: u64,
    pub dropped_returns: u64,
    pub bound: u64,
    /// Value of the goods one raider can carry out in one raid, for stages 1 to 5.
    pub sack_value: [u64; 5],

    /// Health a second for 1 to 4 raiders on the same wall.
    pub ram: [u64; 4],
    pub ram_pct: [u64; 5],
    pub fed_pct: u64,
    pub guarded_pct: u64,
    /// This long without food and nothing is left of a wall.
    pub hunger: u64,
    pub site_mm: u64,
    pub upkeep_team_pct: [u64; 4],
    /// Points of the key parts at a site, and the upkeep in percent. Straight lines between.
    pub upkeep_points: [(u64, u64); 8],
    pub part_points: [u64; 3],
    pub tools_per_site: u64,
    /// An alarm that went off is quiet for this long.
    pub alarm_again: u64,
    /// How long it takes to beat a defence tool.
    pub beat: u64,
    /// And to climb over a wall with a hook.
    pub climb: u64,
    pub smoke: u64,
    pub bait: u64,
    /// Geese and dogs eat one fodder this often; without any they do nothing.
    pub fodder: u64,
    pub portcullis: u64,
    pub homing: u64,
    pub geese_mm: u64,
    pub geese_soft_mm: u64,
    pub mirror_mm: u64,
}

/// Longest time a number may stand for: ten years. With this and `MOST`, no sum can overflow.
const LONGEST: u64 = 10 * 366 * 86_400;
/// Highest percentage, and highest health of a second at a wall.
const MOST: u64 = 10_000;

impl Rules {
    /// `Err` names the number that is missing or makes no sense.
    pub fn read(content: &Content) -> Result<Self, String> {
        let get = |name: &str| {
            let name = format!("raid_{name}");
            let value = content.balance.get(&name).and_then(|v| u64::try_from(*v).ok());
            value.filter(|v| *v <= LONGEST).ok_or(name)
        };
        let some = |name: &str| get(name).and_then(|v| if v > 0 { Ok(v) } else { Err(format!("raid_{name}")) });
        let pct = |name: &str| get(name).and_then(|v| if v <= MOST { Ok(v) } else { Err(format!("raid_{name}")) });
        let time = |name: &str| some(name).map(|v| v * TICKS_PER_SECOND);
        fn list<const N: usize>(one: impl Fn(usize) -> Result<u64, String>) -> Result<[u64; N], String> {
            let mut all = [0; N];
            for (i, x) in all.iter_mut().enumerate() {
                *x = one(i + 1)?;
            }
            Ok(all)
        }
        let at = [0, 5, 10, 20, 40, 80, 160, 320];
        let mut upkeep_points = [(0, 0); 8];
        for (x, points) in upkeep_points.iter_mut().zip(at) {
            *x = (points, pct(&format!("upkeep_pct_at_{points}"))?);
        }
        if upkeep_points.windows(2).any(|w| w[0].1 > w[1].1) {
            return Err("raid_upkeep_pct_at".into());
        }
        let rules = Self {
            length: time("length_seconds")?,
            sign_up_closes: time("sign_up_closes_seconds")?,
            opens_within: time("opens_within_seconds")?,
            agree_pct: pct("agree_pct")?,
            agree_least: some("agree_least")?,
            active_days: some("active_days")?,
            first_stage: get("first_stage")?,
            first_played_hours: get("first_played_hours")?,
            suffered_per_day: some("suffered_per_day")?,
            present: time("present_seconds")?,
            absent_ban_hours: get("absent_ban_hours")?,
            leave_counts: time("leave_counts_seconds")?,
            leave_bonus_pct: pct("leave_bonus_pct")?,
            leave_bonus_days: get("leave_bonus_days")?,
            half_out_pct: pct("half_out_bonus_pct")?.min(100),
            only_outside_pct: pct("only_outside_pct")?.min(100),
            base_blows: some("base_blows")?,
            leave_bonus_tier: get("leave_bonus_tier")?,
            cross_wait: time("cross_wait_seconds")?,
            no_cross_after_hit: time("no_cross_after_hit_seconds")?,
            defender_out: time("defender_out_seconds")?,
            body_stays: time("body_stays_seconds")?,
            steal_tier: some("steal_tier")?,
            // Content that is older than mending has no number for it.
            mend_quiet: time("mend_quiet_seconds").unwrap_or(10 * TICKS_PER_SECOND),
            parts_per_day: get("parts_per_day")?,
            pull: time("pull_seconds")?,
            pull_least_pct: pct("pull_least_pct")?,
            dropped_returns: time("dropped_returns_seconds")?,
            bound: some("bound_days")? * 86_400 * TICKS_PER_SECOND,
            sack_value: list(|i| get(&format!("sack_value_stage_{i}")))?,
            ram: list(|i| pct(&format!("ram_health_{i}")))?,
            ram_pct: list(|i| pct(&format!("ram_pct_stage_{i}")))?,
            fed_pct: pct("wall_fed_pct")?,
            guarded_pct: pct("wall_guarded_pct")?,
            hunger: time("wall_hunger_seconds")?,
            site_mm: some("site_metres")? * 1000,
            upkeep_team_pct: list(|i| pct(&format!("upkeep_pct_team_{i}")))?,
            upkeep_points,
            part_points: list(|i| get(&format!("part_points_tier_{}", i + 2)))?,
            tools_per_site: get("tools_per_site")?,
            alarm_again: time("alarm_again_seconds")?,
            beat: time("beat_tool_seconds")?,
            // Nor for hooks, which are younger still.
            climb: time("climb_seconds").unwrap_or(6 * TICKS_PER_SECOND),
            smoke: time("smoke_seconds")?,
            bait: time("bait_seconds")?,
            // In content from before animals ate, pens held nothing: theirs never eat.
            fodder: if content.balance.contains_key("raid_fodder_seconds") || animals_hold_goods(content) {
                time("fodder_seconds")?
            } else {
                0
            },
            portcullis: time("portcullis_seconds")?,
            homing: time("homing_seconds")?,
            geese_mm: some("geese_metres")? * 1000,
            geese_soft_mm: get("geese_soft_metres")? * 1000,
            mirror_mm: some("mirror_metres")? * 1000,
        };
        if rules.length > LONGEST_RAID {
            return Err("raid_length_seconds".into());
        }
        // A raid that opened as late as allowed can still count.
        if rules.present + rules.opens_within > rules.length {
            return Err("raid_present_seconds".into());
        }
        Ok(rules)
    }

    /// How many must agree and be online: half of the active members, two at least, or one alone.
    pub fn quorum(&self, active: u8) -> u8 {
        let active = u64::from(active.max(1));
        let least = self.agree_least.min(active);
        (active * self.agree_pct).div_ceil(100).max(least).min(active) as u8
    }

    /// The bonus of a team of `active`, of whom `out` went out and `attacked` of those really
    /// attacked the base. Half the team brings most of it, so leaving a guard costs little.
    pub fn bonus(&self, active: u8, out: u64, attacked: u64) -> u64 {
        let active = u64::from(active.max(1));
        let out = out.min(active);
        let attacked = attacked.min(out);
        let share = (attacked * 100 + (out - attacked) * self.only_outside_pct) / active;
        let of_bonus = if share <= 50 {
            self.half_out_pct * share / 50
        } else {
            self.half_out_pct + (100 - self.half_out_pct) * (share - 50) / 50
        };
        self.leave_bonus_pct * of_bonus / 100
    }

    /// Whether one more defence tool may stand at a site that has `standing` of them.
    pub fn room_for_tool(&self, standing: u32) -> bool {
        u64::from(standing) < self.tools_per_site
    }

    /// What one key part adds to the upkeep of the walls around it, also when it lies in a chest.
    pub fn points(&self, tier: u8) -> u64 {
        match tier {
            0..=2 => 0,
            3..=5 => self.part_points[usize::from(tier) - 3],
            _ => self.part_points[2],
        }
    }

    /// The upkeep of the walls at a site, in percent of what the walls cost by themselves.
    pub fn upkeep_pct(&self, points: u64, members: u8) -> u64 {
        let table = &self.upkeep_points;
        let last = table[table.len() - 1];
        let pct = table.windows(2).find(|w| points < w[1].0).map_or(last.1, |w| {
            let ((x0, y0), (x1, y1)) = (w[0], w[1]);
            y0 + (y1 - y0) * (points - x0) / (x1 - x0)
        });
        pct * self.upkeep_team_pct[usize::from(members.clamp(1, 4)) - 1] / 100
    }
}

/// Whether goose pens or kennels take goods, so that fodder can be brought to them.
fn animals_hold_goods(content: &Content) -> bool {
    ["goose_pen", "kennel"].iter().any(|name| {
        let machine = content.find_machine(name).and_then(|id| content.machine(id));
        machine.is_some_and(|m| m.kind == ff_content::MachineKind::Storage)
    })
}
