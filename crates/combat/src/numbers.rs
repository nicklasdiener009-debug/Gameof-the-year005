//! Every number of a fight, read from the balance data. Nothing is written in the code.
use crate::fighter::{Fighter, Parts, WIND};
use crate::strike::{LOOSED_LONG, LOOSED_QUICK};
use ff_content::{Content, ItemId};

macro_rules! numbers {
    ($($(#[$doc:meta])* $group:ident $id:literal { $($field:ident),* $(,)? })*) => {
        $($(#[$doc])* #[derive(Clone, Default, PartialEq, Eq, Debug)] pub struct $group { $(pub $field: i64),* }
        impl $group {
            #[allow(dead_code)] // some are only read under other names
            fn read(content: &Content) -> Result<Self, String> {
                Self::read_as(content, $id)
            }
            fn read_as(content: &Content, id: &str) -> Result<Self, String> {
                Ok(Self { $($field: number(content, &format!("{id}_{}", stringify!($field)))?),* })
            }
        })*
    };
}

fn number(content: &Content, id: &str) -> Result<i64, String> {
    let id = format!("fight_{id}");
    content.balance.get(&id).copied().ok_or(format!("the balance data has no {id}"))
}

numbers! {
    /// One weapon: lengths in mm, turning in degrees a second.
    Weapon "weapon" {
        length,
        accel,
        top_speed,
        inertia,
        full_damage,
        // 1 when it beats instead of cutting and stabbing
        blunt,
        // how long wind-ups and recoveries take, in percent
        pace_pct,
        // how fast somebody walks in a fight with it, in percent
        step_pct,
        // breath: what a blow with it takes from a guard, and what holding one off with it takes, in percent
        crush_pct,
        cover_pct,
        // how long before a blow lands a press of strike still parries it
        beat_steps,
        // damage from behind, in percent
        back_pct,
        // after a blow that landed, so long the next strike comes as quickly as after a parry
        flow_steps,
        // so much longer whoever it struck takes to come round
        shake_steps,
        // breath of a strike, in percent
        cost_pct,
    }
    /// What the head of a made weapon is of, or the limbs of a bow, in percent of the plain weapon's: harm, how long
    /// wind-ups take, breath of a strike, breath it takes from a guard, and blows until it is worn out.
    Head "head" {
        damage_pct,
        pace_pct,
        cost_pct,
        crush_pct,
        wear_pct,
    }
    /// How it is gripped, in percent: length, or the speed of arrows; how heavy it is to turn; how fast one walks with it.
    Grip "grip" {
        length_pct,
        pace_pct,
        cost_pct,
        inertia_pct,
        step_pct,
    }
    /// What is fitted to it. The last three are for bows and staves: the time until the next, until it gives the most,
    /// and the breath of holding it ready.
    Fitting "fitting" {
        beat_steps,
        crush_pct,
        shake_steps,
        cover_pct,
        cost_pct,
        reload_pct,
        long_pct,
        tire_pct,
    }
    /// The bow: how long it is drawn and nocked again, how its arrows fly, and what a shot costs in breath.
    Bow "bow" {
        draw_steps,
        reload_steps,
        speed_mm_s,
        drop_mm_s2,
        life_steps,
        cost,
        // let go after `quick_steps` but before it is full, and held full for `steady_steps`: speed and harm in percent
        quick_steps,
        quick_pct,
        quick_reload_steps,
        steady_steps,
        steady_pct,
        tire_per_s,
    }
    /// One spell: how long it takes to call, how long its mark warns, how wide it bursts, how hard it pushes, for how
    /// long it staggers, and what it costs in breath and casting salt.
    Spell "spell" {
        cast_steps,
        warn_steps,
        radius_mm,
        push_mm_s,
        chill_steps,
        cost,
        salt,
    }
    /// What all spells share: how far off they can be laid, how long it takes to begin the next, and what holding a
    /// ready one does: after `deep_steps` it bursts wider for more salt, and it takes breath.
    Casting "spell" {
        range_mm,
        reload_steps,
        deep_steps,
        deep_radius_pct,
        deep_salt_pct,
        tire_per_s,
        // 1 when gale and frost act on embers that lie within them
        stirs,
    }
    /// A thrust with bare fists: no guard stops it, and it throws whoever has stood long enough off their balance.
    Grab "grab" {
        harm_pct,
        throw_steps,
        push_mm_s,
        footing_steps,
    }
    /// What a piece of armour lets through of each kind of blow, and what its weight costs in speed and breath,
    /// all in percent.
    Make "armour" {
        cut_pct,
        blunt_pct,
        stab_pct,
        weight_pct,
    }
    /// What a lining changes: of what gets through, in percent, and what it weighs more.
    Line "line" {
        cut_pct,
        blunt_pct,
        stab_pct,
        weight_pct,
    }
    /// How strong and fast the arms are, in percent of the weapon's own numbers.
    Strength "strength_pct" {
        power,
        light,
        brace_inertia,
        tired,
        arm_hurt,
        leg_hurt,
        follow,
    }
    /// How far the arms can turn the blade, in degrees.
    Limits "limits" {
        yaw,
        pitch_low,
        pitch_high,
        turn_per_s,
    }
    /// Where the hands go, in mm.
    Arms "arms" {
        shoulder_height,
        hand_distance,
        hand_yaw_pct,
        hand_pitch_pct,
        hand_pitch_offset,
        pull_back,
        thrust,
        reach_accel,
        reach_speed,
        cut,
        lift,
        sink,
        lift_speed,
    }
    /// Blades against blades and bodies.
    Touch "contact" {
        blade_gap,
        bounce_pct,
        bind_drag_pct,
        bite,
        bite_keep_pct,
        body_kg,
    }
    /// Breath, in points of 100.
    Stamina "stamina" {
        clash_min,
        clash_max,
        back_per_s,
        back_after_steps,
        dodge,
    }
    /// A strike runs through fixed parts: wind-up, then committed. Steps of 1/60 s, degrees, points.
    Strike "strike" {
        wind,
        wind_next,
        wind_answer,
        wind_redirect,
        hang,
        cut,
        recover,
        recover_miss,
        next_after,
        guard_after,
        open,
        broken,
        flinch,
        adjust,
        redirect,
        swing_accel,
        swing_top,
        swing_inertia,
        open_pct,
        stab_pct,
        cost,
        cost_redirect,
        cost_cancel,
        together,
        live,
        recover_stab,
    }
    /// A guard covers `width` degrees to each side, `width_stab` against a thrust, from strikers up to `front` degrees
    /// to each side of where the body faces.
    Guard "guard" {
        width,
        width_stab,
        front,
        up,
        beat,
        beat_miss,
        beat_cost,
        again,
        turn_per_step,
        reach,
        cost,
        parry_gain,
        answer,
        lift,
        sink,
        seek,
    }
    /// Feet, in mm and mm a second.
    Move "move" {
        forward,
        back,
        side,
        accel,
        dodge_speed,
        dodge_steps,
        dodge_rest_steps,
        body_gap,
        knock_mm_s,
        knock_keep_pct,
        knock_top,
        most_per_step,
        arena_radius,
        start_gap,
    }
    /// What is allowed for a slow connection, in steps and mm.
    Net "net" {
        wait_cap_steps,
        jitter_steps,
        evade_gap,
        share_pct,
    }
    /// Walls and door posts, in mm.
    Walls "wall" {
        body,
        scrape,
    }
    /// New breath: what comes back to whoever strikes an enemy down, in percent of a whole life and a full stamina.
    Breath "breath" {
        life_pct,
        stamina_pct,
    }
}

/// The seven parts of a body, in the order used everywhere.
pub const PARTS_OF_BODY: [&str; 7] = ["head", "chest", "belly", "left_arm", "right_arm", "left_leg", "right_leg"];

/// The weapons, as `Gear::weapon` counts them, by their names in the balance data.
pub const WEAPONS: [&str; 10] = ["weapon", "axe", "mace", "dagger", "fists", "bow", "shield", "gale", "frost", "ember"];
/// Those that do more than strike.
pub const FISTS: u8 = 4;
pub const BOW: u8 = 5;
pub const SHIELD: u8 = 6;
/// The first of the three staves; each casts its own spell.
pub const GALE: u8 = 7;
/// A spell with this added is a deep one, called by holding a ready staff for longer.
pub const DEEP: u8 = 3;
/// The makes of armour, as `Gear::armour` counts them.
pub const MAKES: [&str; 4] = ["work", "padded", "riveted", "plate"];
/// What armour is lined with. The first is as the factory makes it.
pub const LINES: [&str; 4] = ["plain", "leather", "quilted", "strapped"];
/// A piece of armour in one number: its make, and above that its lining.
pub fn worn_as(make: u8, line: u8) -> u8 {
    make & 3 | (line & 3) << 2
}
pub fn make_of(worn: u8) -> u8 {
    worn & 3
}
pub fn line_of(worn: u8) -> u8 {
    worn >> 2 & 3
}
/// What made weapons are put together from, as `Parts` counts them, by their names in the balance data. The first of each
/// is what the factory uses.
pub const HEADS: [&str; 7] = ["steel", "oak", "iron", "bronze", "crucible", "damask", "sky"];
pub const GRIPS: [&str; 4] = ["plain", "bound", "long", "short"];
pub const FITTINGS: [&str; 4] = ["plain", "counterweight", "heavy", "broad"];
/// The goods for each of them.
const OF_HEADS: [&str; 7] =
    ["steel_bar", "oak_log", "iron_bar", "bronze_bar", "crucible_steel", "damask_steel", "sky_steel"];
const OF_GRIPS: [&str; 4] = ["plank", "leather", "timber_beam", "rope"];
const OF_FITTINGS: [&str; 4] = ["", "lead_bar", "iron_axle", "iron_fitting"];
/// What armour of each make is beaten or sewn from by hand, and the goods of its linings.
const OF_MAKES: [&str; 4] = ["", "linen_cloth", "iron_strap", "steel_plate"];
const OF_LINES: [&str; 4] = ["", "leather", "linen_cloth", "iron_strap"];
/// What a staff calls its spells with.
const OF_STAVES: &str = "casting_salt";

/// The goods for each head, grip and fitting, what a staff takes besides, and then for each make of armour and each
/// lining. An empty name: it takes nothing.
pub fn part_goods() -> [&'static [&'static str]; 6] {
    [&OF_HEADS, &OF_GRIPS, &OF_FITTINGS, &[OF_STAVES], &OF_MAKES, &OF_LINES]
}

/// The bit of a weapon's byte that says that it is a made one.
pub const FINE: u8 = 0x80;

/// The goods from which a piece of armour is put on, by head, body or limbs and by make. Work clothes are free.
pub fn armour_item(part: usize, make: u8) -> Option<&'static str> {
    const ITEMS: [[&str; 3]; 3] = [
        ["padded_cap", "riveted_coif", "plate_helm"],
        ["padded_jack", "riveted_shirt", "plate_breast"],
        ["padded_hose", "riveted_hose", "plate_legs"],
    ];
    ITEMS.get(part)?.get(usize::from(make_of(make)).checked_sub(1)?).copied()
}
/// The piece of armour that goods are, if they are one: for head, body or limbs, and its make.
pub fn armour_of(content: &Content, item: ItemId) -> Option<(usize, u8)> {
    let id = &content.item(item)?.id;
    (0..3).flat_map(|part| (1..4).map(move |make| (part, make))).find(|(p, m)| armour_item(*p, *m) == Some(id))
}

/// What is smithed by hand, in one number: a weapon as `Gear` counts it, or from 16 on armour, 4 for each part of the body
/// and in it the make.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Smithed {
    Weapon(u8),
    Armour { part: usize, make: u8 },
}

impl Smithed {
    pub fn from_number(n: u8) -> Option<Self> {
        match n {
            0..=15 => fine_item(n).map(|_| Self::Weapon(n)),
            16..=27 => Some(Self::Armour { part: usize::from(n - 16) / 4, make: n & 3 }).filter(|s| s.item().is_some()),
            _ => None,
        }
    }
    pub fn number(self) -> u8 {
        match self {
            Self::Weapon(n) => n,
            Self::Armour { part, make } => 16 | (part as u8) << 2 | make,
        }
    }
    /// The goods that it counts as.
    pub fn item(self) -> Option<&'static str> {
        match self {
            Self::Weapon(n) => fine_item(n),
            Self::Armour { part, make } => armour_item(part, make),
        }
    }
    /// Can it have these parts? They are packed as a piece keeps them; of armour they are only its lining.
    pub fn has(self, parts: u8) -> bool {
        match self {
            Self::Weapon(_) => Parts::from_packed(parts).is_some(),
            Self::Armour { .. } => usize::from(parts) < LINES.len(),
        }
    }
    /// The goods that it takes, each kind once. `None` when this content doesn't know how.
    pub fn cost(self, content: &Content, parts: u8) -> Option<Vec<(ItemId, u32)>> {
        let (part, make) = match self {
            Self::Weapon(weapon) => return forge_cost(content, weapon, Parts::from_packed(parts)?),
            Self::Armour { part, make } => (part, make),
        };
        self.item().and_then(|item| content.find_item(item))?;
        let place = ["head", "body", "limbs"].get(part)?;
        let line = OF_LINES.get(usize::from(parts))?;
        let kind = format!("forge_{}_{place}", MAKES[usize::from(make)]);
        let mut cost = vec![(content.find_item(OF_MAKES[usize::from(make)])?, forge_amount(content, &kind)?)];
        if !line.is_empty() {
            let (item, more) = (content.find_item(line)?, forge_amount(content, "forge_lining")?);
            match cost.iter_mut().find(|(i, _)| *i == item) {
                Some((_, n)) => *n += more,
                None => cost.push((item, more)),
            }
        }
        Some(cost)
    }
}

fn forge_amount(content: &Content, id: &str) -> Option<u32> {
    content.balance.get(id).map(|n| (*n).clamp(0, 1000) as u32)
}

/// The hammer blows on a piece.
pub const BLOWS: usize = 5;

/// How well somebody has worked, from 0 to 100. First how hot the piece was when it came out of the fire, in percent of
/// white heat, then for each blow how far off the beat it fell, in steps with 128 for right on it. Bad work gives the piece too.
pub fn good_work(content: &Content, work: [u8; BLOWS + 1]) -> u32 {
    let of = |id: &str, else_: i64| content.balance.get(id).copied().unwrap_or(else_).max(1);
    let [heat, blows @ ..] = work;
    let off = (i64::from(heat) - of("smith_heat_pct", 85)).abs();
    let heat = (100 - (off - of("smith_heat_near_pct", 8)).max(0) * 4).max(0);
    let (near, wide) = (of("smith_beat_near_steps", 4), of("smith_beat_wide_steps", 16));
    let one = |b: u8| 100 - ((i64::from(b) - 128).abs() - near).clamp(0, wide) * 100 / wide;
    let blows = blows.into_iter().map(one).sum::<i64>() / BLOWS as i64;
    ((heat + 3 * blows) / 4) as u32
}

/// The goods that a made weapon counts as. Bare hands are nobody's work.
pub fn fine_item(weapon: u8) -> Option<&'static str> {
    const ITEMS: [&str; 10] = [
        "fine_longsword",
        "fine_axe",
        "fine_mace",
        "fine_dagger",
        "",
        "fine_bow",
        "fine_shield",
        "gale_staff",
        "frost_staff",
        "ember_staff",
    ];
    ITEMS.get(usize::from(weapon)).copied().filter(|item| !item.is_empty())
}
/// The weapon that goods are, if they are one.
pub fn weapon_of(content: &Content, item: ItemId) -> Option<u8> {
    let id = &content.item(item)?.id;
    (0..WEAPONS.len() as u8).find(|w| fine_item(*w) == Some(id))
}

/// More blows than any piece lasts: a piece keeps its number in 9 bits.
const MOST_BLOWS: i64 = 500;

/// The blows that a new piece made of these goods takes or gives.
pub fn full_wear(content: &Content, item: ItemId, parts: Parts) -> u16 {
    let made = weapon_of(content, item).is_some();
    let (number, else_) = if made { ("gear_wear_weapon", 60) } else { ("gear_wear_armour", 30) };
    let blows = content.balance.get(number).copied().unwrap_or(else_);
    let of = |n: usize| content.balance.get(&format!("fight_head_{}_wear_pct", HEADS[n])).copied().unwrap_or(100);
    let pct = if made { of(usize::from(parts.head).min(HEADS.len() - 1)) } else { 100 };
    (blows * pct / 100).clamp(1, MOST_BLOWS) as u16
}

/// The same for one that somebody has smithed so well, see `good_work`.
pub fn most_wear(content: &Content, item: ItemId, parts: Parts, good: u32) -> u16 {
    let more = i64::from(good.min(100)) * content.balance.get("smith_wear_pct").map_or(0, |n| (*n).clamp(0, 100));
    (i64::from(full_wear(content, item, parts)) * (10_000 + more) / 10_000).clamp(1, MOST_BLOWS) as u16
}

/// The goods that making this weapon by hand of these parts takes, each kind once. `None` when there is no such weapon
/// or this content doesn't know how.
pub fn forge_cost(content: &Content, weapon: u8, parts: Parts) -> Option<Vec<(ItemId, u32)>> {
    fine_item(weapon).and_then(|item| content.find_item(item))?;
    let amount = |id: &str| forge_amount(content, &format!("forge_{id}"));
    let name = WEAPONS[usize::from(weapon)];
    let mut cost: Vec<(ItemId, u32)> = vec![];
    let mut add = |item: &str, amount: u32| {
        let item = content.find_item(item)?;
        match cost.iter_mut().find(|(i, _)| *i == item) {
            _ if amount == 0 => {}
            Some((_, n)) => *n += amount,
            None => cost.push((item, amount)),
        }
        Some(())
    };
    add(OF_HEADS.get(usize::from(parts.head))?, amount(&format!("{name}_head"))?)?;
    add(OF_GRIPS.get(usize::from(parts.grip))?, amount("grip")?)?;
    match *OF_FITTINGS.get(usize::from(parts.fitting))? {
        "" => {}
        fitting => add(fitting, amount("fitting")?)?,
    }
    if weapon >= GALE {
        add(OF_STAVES, amount("salt")?)?;
    }
    Some(cost)
}

/// What it takes to mend a piece with `left` blows left: a share of what the goods are made of, in proportion to what
/// is worn off, and no less than one of each. `None` when there is nothing to mend.
pub fn mend_cost(content: &Content, item: ItemId, parts: Parts, left: u16) -> Option<Vec<(ItemId, u32)>> {
    let full = u64::from(full_wear(content, item, parts));
    let worn = full.checked_sub(left.into()).filter(|n| *n > 0)?;
    let share = content.balance.get("gear_mend_pct").map_or(50, |n| (*n).clamp(1, 100) as u64);
    let whole = weapon_of(content, item).and_then(|w| forge_cost(content, w, parts)).or_else(|| {
        let recipe = content.recipes.iter().find(|r| r.outputs.iter().any(|(i, _)| *i == item))?;
        Some(recipe.inputs.clone())
    })?;
    let part = |n: u32| (u64::from(n) * share * worn).div_ceil(100 * full).max(1) as u32;
    Some(whole.into_iter().map(|(i, n)| (i, part(n))).collect())
}
/// The piece that covers each part of the body: head, body or limbs.
pub const PIECE: [usize; 7] = [0, 1, 1, 2, 2, 2, 2];

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Rules {
    pub weapons: [Weapon; 10],
    pub bow: Bow,
    /// Those of the staves, from `GALE` on.
    pub spells: [Spell; 3],
    pub casting: Casting,
    pub grab: Grab,
    pub armour: [Make; 4],
    pub lines: [Line; 4],
    pub strength_pct: Strength,
    /// What made weapons are put together from.
    pub heads: [Head; 7],
    pub grips: [Grip; 4],
    pub fittings: [Fitting; 4],
    /// Every weapon of all parts it can have, worked out once: see `made_of`. Harm is not in it, for that is rounded late.
    made: Vec<Weapon>,
    /// Only bare hands are free: every other weapon has to be made.
    pub weapons_are_made: bool,
    pub limits: Limits,
    pub arms: Arms,
    pub contact: Touch,
    pub stamina: Stamina,
    pub strike: Strike,
    pub guard: Guard,
    pub mv: Move,
    pub net: Net,
    pub breath: Breath,
    pub wall: Walls,
    pub life: i64,
    /// What each part can take before it is worn out. Nobody dies from a worn part.
    pub health: [i64; 7],
    /// Damage to a part, in percent of the weapon's.
    pub part_pct: [i64; 7],
    /// Yaw and pitch of the guarding blade, for every 30 degrees of the clock.
    pub poses: [[i64; 2]; 12],
}

impl Rules {
    /// What has to hold between the numbers, whatever values the balance data gives them.
    fn sound(&self) -> Result<(), String> {
        // or a guard raised after the blow could still count
        if self.net.jitter_steps >= self.guard.up {
            return Err("fight_net_jitter_steps must be less than fight_guard_up".into());
        }
        // or a fighter could turn the blade to where no message can describe it
        if self.limits.yaw > 180 || self.limits.pitch_low < -180 || self.limits.pitch_high > 180 {
            return Err("fight_limits must stay within half a turn".into());
        }
        let open = self.strike.open_pct.max(100);
        for (w, name) in self.weapons.iter().zip(WEAPONS) {
            for make in &self.armour {
                for part in self.part_pct {
                    for stab in [false, true] {
                        // a lining only takes away from it
                        let taken = make.lets(w, stab) * if stab { self.strike.stab_pct } else { 100 } / 100;
                        // no blow takes more than 45 of 100, whoever wears whatever
                        if w.full_damage * part * taken / 100 * open / 10_000 * 100 > 45 * self.life {
                            return Err(format!("fight_{name}: one blow takes more than 45 percent of a life"));
                        }
                    }
                }
            }
        }
        Ok(())
    }

    pub fn new(content: &Content) -> Result<Self, String> {
        if !content.balance.contains_key("fight_grab_footing_steps") {
            return Self::new(&before_gear(content));
        }
        let mut rules = Self {
            weapons: Default::default(),
            armour: Default::default(),
            lines: Default::default(),
            strength_pct: Strength::read(content)?,
            heads: Default::default(),
            grips: Default::default(),
            fittings: Default::default(),
            made: vec![],
            weapons_are_made: number(content, "weapons_are_made").unwrap_or(0) != 0,
            limits: Limits::read(content)?,
            arms: Arms::read(content)?,
            contact: Touch::read(content)?,
            stamina: Stamina::read(content)?,
            strike: Strike::read(content)?,
            bow: Bow::read(content)?,
            spells: Default::default(),
            casting: Casting::read(content)?,
            grab: Grab::read(content)?,
            guard: Guard::read(content)?,
            mv: Move::read(content)?,
            net: Net::read(content)?,
            breath: Breath::read(content)?,
            wall: Walls::read(content)?,
            life: number(content, "life")?,
            health: [0; 7],
            part_pct: [0; 7],
            poses: [[0; 2]; 12],
        };
        for (w, name) in rules.weapons.iter_mut().zip(WEAPONS) {
            *w = Weapon::read_as(content, name)?;
        }
        for (h, name) in rules.heads.iter_mut().zip(HEADS) {
            *h = Head::read_as(content, &format!("head_{name}")).unwrap_or(Head {
                // content from before weapons had parts only knows fine ones, or not even these
                damage_pct: number(content, "fine_damage_pct").unwrap_or(100),
                pace_pct: 100,
                cost_pct: 100,
                crush_pct: 100,
                wear_pct: 100,
            });
        }
        for (g, name) in rules.grips.iter_mut().zip(GRIPS) {
            let none = Grip { length_pct: 100, pace_pct: 100, cost_pct: 100, inertia_pct: 100, step_pct: 100 };
            *g = Grip::read_as(content, &format!("grip_{name}")).unwrap_or(none);
        }
        for (f, name) in rules.fittings.iter_mut().zip(FITTINGS) {
            *f = Fitting::read_as(content, &format!("fitting_{name}")).unwrap_or(Fitting {
                beat_steps: 0,
                crush_pct: 100,
                shake_steps: 0,
                cover_pct: 100,
                cost_pct: 100,
                reload_pct: 100,
                long_pct: 100,
                tire_pct: 100,
            });
        }
        for w in 0..WEAPONS.len() {
            for n in 0..PARTS_IN_ALL {
                rules.made.push(rules.made_of(w, n));
            }
        }
        for (s, name) in rules.spells.iter_mut().zip(&WEAPONS[usize::from(GALE)..]) {
            *s = Spell::read_as(content, name)?;
        }
        for (m, name) in rules.armour.iter_mut().zip(MAKES) {
            *m = Make::read_as(content, &format!("armour_{name}"))?;
        }
        for (l, name) in rules.lines.iter_mut().zip(LINES) {
            // content from before armour was lined
            let none = Line { cut_pct: 100, blunt_pct: 100, stab_pct: 100, weight_pct: 0 };
            *l = Line::read_as(content, &format!("line_{name}")).unwrap_or(none);
        }
        for (i, part) in PARTS_OF_BODY.iter().enumerate() {
            rules.health[i] = number(content, &format!("health_{part}"))?;
            rules.part_pct[i] = number(content, &format!("part_pct_{part}"))?;
        }
        for (i, pose) in rules.poses.iter_mut().enumerate() {
            *pose = [
                number(content, &format!("pose_{}_yaw", i * 30))?,
                number(content, &format!("pose_{}_pitch", i * 30))?,
            ];
        }
        rules.sound()?;
        Ok(rules)
    }
}

/// How many ways there are to put one weapon together, as `Rules::made` counts them.
const PARTS_IN_ALL: usize = HEADS.len() * GRIPS.len() * FITTINGS.len();
fn place(p: Parts) -> usize {
    (usize::from(p.head) * GRIPS.len() + usize::from(p.grip)) * FITTINGS.len() + usize::from(p.fitting)
}

impl Rules {
    /// The numbers of weapon `w` of the parts at place `n`.
    fn made_of(&self, w: usize, n: usize) -> Weapon {
        let fitting = &self.fittings[n % FITTINGS.len()];
        let grip = &self.grips[n / FITTINGS.len() % GRIPS.len()];
        let head = &self.heads[n / FITTINGS.len() / GRIPS.len()];
        let mut w = self.weapons[w].clone();
        w.length = w.length * grip.length_pct / 100;
        w.inertia = w.inertia * grip.inertia_pct / 100;
        w.step_pct = w.step_pct * grip.step_pct / 100;
        w.pace_pct = w.pace_pct * head.pace_pct * grip.pace_pct / 10_000;
        w.cost_pct = w.cost_pct * head.cost_pct * grip.cost_pct / 10_000 * fitting.cost_pct / 100;
        w.crush_pct = w.crush_pct * head.crush_pct * fitting.crush_pct / 10_000;
        w.cover_pct = w.cover_pct * fitting.cover_pct / 100;
        w.beat_steps += fitting.beat_steps;
        w.shake_steps += fitting.shake_steps;
        w
    }
    /// What the parts of the weapon in this hand change. `None` for a plain one.
    fn parts(&self, f: &Fighter) -> Option<(&Head, &Grip, &Fitting)> {
        let p = f.gear.fine.then_some(f.gear.parts)?;
        let head = self.heads.get(usize::from(p.head))?;
        Some((head, self.grips.get(usize::from(p.grip))?, self.fittings.get(usize::from(p.fitting))?))
    }
    /// The harm of a blow with it, in percent of the plain weapon's.
    pub(crate) fn harm_pct(&self, f: &Fighter) -> i64 {
        self.parts(f).map_or(100, |(head, ..)| head.damage_pct)
    }
}

/// Longer than anybody holds anything.
const NEVER: i64 = 1_000_000;

/// Old saves carry the content of their day, from before there were these weapons and armour: whatever it lacks is
/// filled in so that every new weapon is the sword and no armour changes anything.
fn before_gear(content: &Content) -> Content {
    let mut content = content.clone();
    let content_beat = content.balance.get("fight_guard_beat").copied().unwrap_or(6);
    let mut put = |id: String, value| {
        content.balance.entry(id).or_insert(value);
    };
    put("fight_weapon_blunt".into(), 0);
    put("fight_weapon_pace_pct".into(), 100);
    put("fight_weapon_step_pct".into(), 100);
    // from before every weapon had its own way of fighting
    let beat = content_beat;
    for (field, value) in [("crush", 100), ("cover", 100), ("back", 100), ("cost", 100)] {
        put(format!("fight_weapon_{field}_pct"), value);
    }
    for (field, value) in [("beat", beat), ("flow", 0), ("shake", 0)] {
        put(format!("fight_weapon_{field}_steps"), value);
    }
    for field in ["harm_pct", "throw_steps", "push_mm_s", "footing_steps"] {
        put(format!("fight_grab_{field}"), 0);
    }
    for (field, value) in [("deep_steps", NEVER), ("deep_radius_pct", 100), ("deep_salt_pct", 100), ("tire_per_s", 0)] {
        put(format!("fight_spell_{field}"), value);
    }
    put("fight_spell_stirs".into(), 0);
    let held = [("quick_steps", NEVER), ("quick_pct", 100), ("quick_reload_steps", 90), ("steady_steps", NEVER)];
    for (field, value) in held.into_iter().chain([("steady_pct", 100), ("tire_per_s", 0)]) {
        put(format!("fight_bow_{field}"), value);
    }
    for make in MAKES {
        for (field, value) in [("cut", 100), ("blunt", 100), ("stab", 100), ("weight", 0)] {
            put(format!("fight_armour_{make}_{field}_pct"), value);
        }
    }
    let bow = [("draw_steps", 45), ("reload_steps", 90), ("speed_mm_s", 32_000), ("drop_mm_s2", 9810)];
    for (field, value) in bow.into_iter().chain([("life_steps", 180), ("cost", 12)]) {
        put(format!("fight_bow_{field}"), value);
    }
    put("fight_spell_range_mm".into(), 16_000);
    put("fight_spell_reload_steps".into(), 120);
    for name in &WEAPONS[usize::from(GALE)..] {
        let spell = [("cast_steps", 90), ("warn_steps", 60), ("radius_mm", 2000), ("push_mm_s", 0)];
        for (field, value) in spell.into_iter().chain([("chill_steps", 0), ("cost", 25), ("salt", 0)]) {
            put(format!("fight_{name}_{field}"), value);
        }
    }
    let sword: Vec<_> = content
        .balance
        .iter()
        .filter_map(|(id, v)| Some((id.strip_prefix("fight_weapon_")?.to_string(), *v)))
        .collect();
    for weapon in &WEAPONS[1..] {
        for (field, value) in &sword {
            content.balance.entry(format!("fight_{weapon}_{field}")).or_insert(*value);
        }
    }
    content
}

/// Steps to make a weapon ready, from when on it can be let go before that, and how long it is held ready for more;
/// the steps until the next can be begun, breath of a shot, and breath a second of holding it ready.
#[derive(Clone, Copy)]
pub(crate) struct Ready {
    pub make: i64,
    pub quick: i64,
    pub long: i64,
    pub reload: i64,
    pub quick_reload: i64,
    pub cost: i64,
    pub tire: i64,
}

impl Make {
    /// How much gets through of a blow with this weapon, in percent.
    fn lets(&self, w: &Weapon, stab: bool) -> i64 {
        match (w.blunt > 0, stab) {
            (true, _) => self.blunt_pct,
            (_, true) => self.stab_pct,
            _ => self.cut_pct,
        }
    }
}

impl Rules {
    /// The spell of the staff in this hand, if it is one.
    pub fn spell(&self, f: &Fighter) -> Option<&Spell> {
        self.spells.get(usize::from(f.gear.weapon.checked_sub(GALE)?))
    }
    /// How a weapon is made ready that is held and let go, a bow or a staff.
    pub(crate) fn readies(&self, f: &Fighter) -> Option<Ready> {
        let plain = self.plain_ready(f)?;
        let Some((head, grip, fitting)) = self.parts(f) else { return Some(plain) };
        let pace = |n: i64| n * head.pace_pct * grip.pace_pct / 10_000;
        Some(Ready {
            make: pace(plain.make),
            quick: pace(plain.quick),
            long: plain.long * fitting.long_pct / 100,
            reload: plain.reload * fitting.reload_pct / 100,
            quick_reload: plain.quick_reload * fitting.reload_pct / 100,
            cost: plain.cost * head.cost_pct * grip.cost_pct / 10_000 * fitting.cost_pct / 100,
            tire: plain.tire * fitting.tire_pct / 100,
        })
    }
    /// The breath of the next strike, shot or spell, in thousandths of a point.
    pub fn next_cost(&self, f: &Fighter) -> i64 {
        self.readies(f).map_or_else(|| self.strike_cost(f), |ready| ready.cost * 1000)
    }
    fn plain_ready(&self, f: &Fighter) -> Option<Ready> {
        if let Some(s) = self.spell(f) {
            let c = &self.casting;
            return Some(Ready {
                make: s.cast_steps,
                quick: s.cast_steps,
                long: c.deep_steps,
                reload: c.reload_steps,
                quick_reload: c.reload_steps,
                cost: s.cost,
                tire: c.tire_per_s,
            });
        }
        let b = &self.bow;
        (f.gear.weapon == BOW).then_some(Ready {
            make: b.draw_steps,
            quick: b.quick_steps.min(b.draw_steps),
            long: b.steady_steps,
            reload: b.reload_steps,
            quick_reload: b.quick_reload_steps,
            cost: b.cost,
            tire: b.tire_per_s,
        })
    }
    /// Is this one making a bow or a staff ready, or holding it so?
    pub fn holds_ready(&self, f: &Fighter) -> bool {
        !f.bare && f.phase == WIND && self.readies(f).is_some()
    }
    /// For a weapon that is held ready: the steps after which it can be let go, and after which it gives the most.
    pub fn holds(&self, f: &Fighter) -> Option<(i64, i64)> {
        self.readies(f).map(|ready| (ready.quick, ready.make + ready.long))
    }
    /// How fast an arrow leaves the bow of somebody who has just let go, in mm a second.
    pub fn arrow_speed(&self, f: &Fighter) -> i64 {
        let pct = match f.spent {
            LOOSED_QUICK => self.bow.quick_pct,
            LOOSED_LONG => self.bow.steady_pct,
            _ => 100,
        };
        let long = self.parts(f).map_or(100, |(_, grip, _)| grip.length_pct);
        self.bow.speed_mm_s * pct / 100 * long / 100
    }
    /// A grab: no guard stops it.
    pub(crate) fn grabs(&self, f: &Fighter, stab: bool) -> bool {
        stab && f.gear.weapon == FISTS && self.grab.throw_steps > 0
    }
    /// The breath of a strike, in thousandths of a point.
    pub fn strike_cost(&self, f: &Fighter) -> i64 {
        self.strike.cost * 10 * self.weapon(f).cost_pct
    }
    /// The spell of a cast: `spell` counts the staves, and once more the deep ones, which burst wider for more salt.
    pub fn cast(&self, spell: u8) -> Option<Spell> {
        let n = self.spells.len();
        let mut s = self.spells.get(usize::from(spell) % n).filter(|_| usize::from(spell) < 2 * n)?.clone();
        if usize::from(spell) >= n {
            s.radius_mm = s.radius_mm * self.casting.deep_radius_pct / 100;
            s.salt = (s.salt * self.casting.deep_salt_pct).div_euclid(100);
        }
        Some(s)
    }
    pub fn weapon(&self, f: &Fighter) -> &Weapon {
        let w = usize::from(f.gear.weapon).min(self.weapons.len() - 1);
        let made = if f.gear.fine { self.made.get(w * PARTS_IN_ALL + place(f.gear.parts)) } else { None };
        made.unwrap_or(&self.weapons[w])
    }
    fn make(&self, f: &Fighter, piece: usize) -> &Make {
        &self.armour[usize::from(make_of(f.gear.armour[piece]))]
    }
    fn line(&self, f: &Fighter, piece: usize) -> &Line {
        &self.lines[usize::from(line_of(f.gear.armour[piece]))]
    }
    /// How much of a blow of `by` gets through to this part of `struck`, in percent.
    pub(crate) fn lets(&self, by: &Fighter, struck: &Fighter, part: usize) -> i64 {
        let (weapon, line) = (self.weapon(by), self.line(struck, PIECE[part]));
        let line = match (weapon.blunt > 0, by.stab) {
            (true, _) => line.blunt_pct,
            (_, true) => line.stab_pct,
            _ => line.cut_pct,
        };
        self.make(struck, PIECE[part]).lets(weapon, by.stab) * line / 100
    }
    /// What is left of speed and breath under the weight of the armour, in percent.
    pub(crate) fn light(&self, f: &Fighter) -> i64 {
        100 - (0..3).map(|piece| self.make(f, piece).weight_pct + self.line(f, piece).weight_pct).sum::<i64>()
    }
}
