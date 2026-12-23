//! Every number of a fight, read from the balance data. Nothing is written in the code.
use crate::fighter::{Fighter, WIND};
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
/// The bit of a weapon's byte that says that it is a fine one.
pub const FINE: u8 = 0x80;

/// The goods from which a piece of armour is put on, by head, body or limbs and by make. Work clothes are free.
pub fn armour_item(part: usize, make: u8) -> Option<&'static str> {
    const ITEMS: [[&str; 3]; 3] = [
        ["padded_cap", "riveted_coif", "plate_helm"],
        ["padded_jack", "riveted_shirt", "plate_breast"],
        ["padded_hose", "riveted_hose", "plate_legs"],
    ];
    ITEMS.get(part)?.get(usize::from(make).checked_sub(1)?).copied()
}

/// The goods from which a weapon is a fine one. A plain weapon is free; fists and staves are never fine.
pub fn fine_item(weapon: u8) -> Option<&'static str> {
    const ITEMS: [&str; 7] = ["fine_longsword", "fine_axe", "fine_mace", "fine_dagger", "", "fine_bow", "fine_shield"];
    ITEMS.get(usize::from(weapon)).copied().filter(|item| !item.is_empty())
}
/// The blows that a new piece made of these goods takes or gives.
pub fn full_wear(content: &Content, item: ItemId) -> u16 {
    let fine = content.item(item).is_some_and(|i| i.id.starts_with("fine_"));
    let (number, else_) = if fine { ("gear_wear_weapon", 60) } else { ("gear_wear_armour", 30) };
    content.balance.get(number).map_or(else_, |n| (*n).clamp(1, u16::MAX.into()) as u16)
}

/// What it takes to mend a piece with `left` blows left: a share of what the goods are made of, in proportion to what
/// is worn off, and no less than one of each. `None` when there is nothing to mend.
pub fn mend_cost(content: &Content, item: ItemId, left: u16) -> Option<Vec<(ItemId, u32)>> {
    let full = u64::from(full_wear(content, item));
    let worn = full.checked_sub(left.into()).filter(|n| *n > 0)?;
    let share = content.balance.get("gear_mend_pct").map_or(50, |n| (*n).clamp(1, 100) as u64);
    let recipe = content.recipes.iter().find(|r| r.outputs.iter().any(|(i, _)| *i == item))?;
    let part = |n: u32| (u64::from(n) * share * worn).div_ceil(100 * full).max(1) as u32;
    Some(recipe.inputs.iter().map(|&(i, n)| (i, part(n))).collect())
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
    pub strength_pct: Strength,
    /// What a blow of a fine weapon takes, in percent of the plain one's.
    pub fine_pct: i64,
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
            strength_pct: Strength::read(content)?,
            // content from before there were fine weapons knows no difference
            fine_pct: number(content, "fine_damage_pct").unwrap_or(100),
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
        for (s, name) in rules.spells.iter_mut().zip(&WEAPONS[usize::from(GALE)..]) {
            *s = Spell::read_as(content, name)?;
        }
        for (m, name) in rules.armour.iter_mut().zip(MAKES) {
            *m = Make::read_as(content, &format!("armour_{name}"))?;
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
        self.bow.speed_mm_s * pct / 100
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
        &self.weapons[usize::from(f.gear.weapon).min(self.weapons.len() - 1)]
    }
    fn make(&self, f: &Fighter, piece: usize) -> &Make {
        &self.armour[usize::from(f.gear.armour[piece]).min(self.armour.len() - 1)]
    }
    /// How much of a blow of `by` gets through to this part of `struck`, in percent.
    pub(crate) fn lets(&self, by: &Fighter, struck: &Fighter, part: usize) -> i64 {
        self.make(struck, PIECE[part]).lets(self.weapon(by), by.stab)
    }
    /// What is left of speed and breath under the weight of the armour, in percent.
    pub(crate) fn light(&self, f: &Fighter) -> i64 {
        100 - (0..3).map(|piece| self.make(f, piece).weight_pct).sum::<i64>()
    }
}
