use serde::Deserialize;
use std::collections::BTreeMap;
macro_rules! nums { ($n:ident { $($f:ident),* $(,)? }) => { #[derive(Deserialize, Clone, Debug)] #[serde(deny_unknown_fields)] pub struct $n { $(pub $f: i64),* } } }
nums!(Control { yaw_limit, pitch_min, pitch_max, arm_back, arm_normal, arm_thrust, arm_speed, arm_accel, soft_strength_pct, brake_pct, guard_turn_ms, guard_center, guard_pitch_zero, roll_speed, guard_accel_pct, guard_top_pct, guard_inertia_pct, body_turn });
nums!(Move { forward, back, side, accel, dodge_speed, dodge_ms, dodge_cooldown_ms, dodge_stamina, min_gap });
nums!(Contact { thickness, bounce_pct, rebound_pct, separate_speed, rearm_ms, flinch_ms, flinch_pct, caught_blow_min });
nums!(Stamina { max, drain_per_s, drain_min_error, regen_per_s, regen_wait_ms, empty_strength_pct, stop_600dps });
nums!(Thrust { min_speed, full_speed });
nums!(Wounds { arm_weakest_pct, leg_slowest_pct, ruined_arm_pct, ruined_leg_pct, splinted_ruined_pct, splinted_broken_pct, tourniquet_pct, blood_back_per_s_milli, chest_regen_worst_pct, bleed_from, deep_bleed_from, bleed_per_s_milli, deep_bleed_per_s_milli, stomach_bleed_pct, blood, blood_weak_from, blood_weakest_pct, break_from, broken_pct, spill_pct, dizzy_from, dizzy_ms });
nums!(Network { hold_cap_ms, interp_ms, window_ticks, forgive, dodge_slack, extrapolate_ms });
nums!(Item { seconds, lasts_s, after_s });
nums!(Tier { damage, soak });
#[derive(Deserialize, Clone, Debug)] #[serde(deny_unknown_fields)]
pub struct Treatment { pub friend_time_pct: i64, pub friend_reach: i64, pub walk_pct: i64, pub salve_hp_per_s_milli: i64, pub surgeon_health_pct: i64, pub dirty_salve_pct: i64, pub poppy_floor_pct: i64, pub blur_shake_pct: i64, pub wine_stamina: i64, pub wine_flinch_pct: i64, pub wine_again_s: i64, pub drunk_shake_pct: i64, pub items: BTreeMap<String, Item> }
pub const ITEMS: [&str; 8] = ["linen_bandage", "boiled_bandage", "tourniquet", "splint", "surgeon_kit", "herbal_salve", "poppy_brew", "strong_wine"];
fn hundred() -> i64 { 100 }
/// what a swappable weapon part changes, in percent of the plain weapon
#[derive(Deserialize, Clone, Debug)] #[serde(deny_unknown_fields, default)]
pub struct Change { pub length: i64, pub inertia: i64, pub accel: i64, pub top: i64, pub cut: i64, pub thrust: i64, pub stamina_pct: i64, pub arm: i64 }
impl Default for Change { fn default() -> Self { let h = hundred(); Change { length: h, inertia: h, accel: h, top: h, cut: h, thrust: h, stamina_pct: h, arm: h } } }
#[derive(Deserialize, Clone, Debug)] #[serde(deny_unknown_fields)] pub struct Builds { pub blades: BTreeMap<String, Change>, pub grips: BTreeMap<String, Change>, pub pommels: BTreeMap<String, Change> }
#[derive(Deserialize, Clone, Debug)] #[serde(deny_unknown_fields)]
pub struct Weapon { pub length: i64, pub inertia: i64, pub accel: i64, pub top: i64, pub cut: i64, pub thrust: i64, pub min_speed: i64, pub full_speed: i64, pub blunt_pct: i64, pub stamina_pct: i64, pub two_hands: bool, pub guard_length: i64, pub walk_pct: i64, #[serde(default = "hundred")] pub arm: i64 }
impl Weapon { pub fn with(&self, c: &Change) -> Weapon { let m = |a: i64, p: i64| a * p / 100; let mut w = self.clone(); w.length = m(w.length, c.length); w.guard_length = m(w.guard_length, c.length); w.inertia = m(w.inertia, c.inertia); w.accel = m(w.accel, c.accel); w.top = m(w.top, c.top); w.cut = m(w.cut, c.cut); w.thrust = m(w.thrust, c.thrust); w.stamina_pct = m(w.stamina_pct, c.stamina_pct); w.arm = m(w.arm, c.arm); w } }
#[derive(Deserialize, Clone, Debug)] pub struct Part { pub health: i64, pub kills: bool }
#[derive(Deserialize, Clone, Debug)] pub struct Parts { pub head: Part, pub chest: Part, pub stomach: Part, pub arm: Part, pub leg: Part }
#[derive(Deserialize, Clone, Debug)] pub struct ArmourSet { pub head: [i64; 2], pub chest: [i64; 2], pub stomach: [i64; 2], pub arm: [i64; 2], pub leg: [i64; 2], pub move_pct: i64, pub swing_pct: i64 }
#[derive(Deserialize, Clone, Debug)] pub struct Armour { pub gap_end_permille: i64, pub gap_leak_pct: i64, pub sets: BTreeMap<String, ArmourSet> }
#[derive(Deserialize, Clone, Debug)]
pub struct Data { #[serde(rename = "schemaVersion")] pub schema: i64, pub tick_hz: i64, pub part_steps: i64, pub control: Control, #[serde(rename = "move")] pub mv: Move, pub contact: Contact, pub stamina: Stamina,
    pub weapons: BTreeMap<String, Weapon>, pub thrust: Thrust, pub parts: Parts, pub wounds: Wounds, pub armour: Armour, pub treatment: Treatment, pub builds: BTreeMap<String, Builds>, pub tiers: BTreeMap<String, Tier>, pub network: Network }
impl Data {
    pub fn load() -> Data { Data::with(&std::env::var("BLADE_SET").unwrap_or_default()) }
    /// the data file with changes such as "network.hold_cap_ms=100,contact.thickness=50", for experiments
    pub fn with(set: &str) -> Data { let mut v: serde_json::Value = serde_json::from_str(include_str!("../blade.data.json")).expect("blade.data.json");
        for x in set.split(',').filter(|x| !x.is_empty()) { let (k, n) = x.split_once('=').expect("name=number"); let p = format!("/{}", k.replace('.', "/")); *v.pointer_mut(&p).unwrap_or_else(|| panic!("no {k}")) = serde_json::from_str(n).expect("number"); }
        serde_json::from_value(v).expect("blade.data.json") }
    pub fn item(&self, i: usize) -> &Item { &self.treatment.items[ITEMS[i]] }
    pub fn ticks(&self, ms: i64) -> i64 { (ms * self.tick_hz + 500) / 1000 }
    pub fn part(&self, i: usize) -> &Part { match i { 0 => &self.parts.head, 1 => &self.parts.chest, 2 => &self.parts.stomach, 3 | 4 => &self.parts.arm, _ => &self.parts.leg } }
}
impl ArmourSet { pub fn part(&self, i: usize) -> [i64; 2] { match i { 0 => self.head, 1 => self.chest, 2 => self.stomach, 3 | 4 => self.arm, _ => self.leg } } }
