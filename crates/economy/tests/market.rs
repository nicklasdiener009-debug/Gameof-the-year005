use ff_api::TeamId;
use ff_content::Content;
use ff_economy::*;
const DATA: &str = include_str!("../market.json");
fn content() -> Content {
    Content::load(std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data").as_path()).unwrap()
}
#[test]
fn shipped() {
    let rules = Rules::load(&content(), DATA).unwrap();
    assert_eq!(rules.bell_ticks(), 24000);
    assert_eq!(Market::new(rules, &[TeamId(1); 4]), Err(Error::InvalidRoster));
}

use ff_content::ItemId;
const A: TeamId = TeamId(0);
const TEAMS: [TeamId; 5] = [A, TeamId(1), TeamId(2), TeamId(3), TeamId(4)];
fn hourly() -> String {
    DATA.replacen('{', r#"{"bellMinutes":60,"#, 1)
}

fn setup(data: &str, count: usize) -> (Market, ItemId, ItemId) {
    let c = content();
    let m = Market::new(Rules::load(&c, data).unwrap(), &TEAMS[..count]).unwrap();
    (m, c.find_item("rope").unwrap(), c.find_item("iron_ore").unwrap())
}

#[test]
fn pressure_bounds_and_fifth_seat() {
    let (mut m, r, _) = setup(&hourly(), 4);
    for (b, p) in [90, 80, 70, 60, 60, 70, 80, 90, 100, 110, 120, 130, 140].into_iter().enumerate() {
        if b < 5 {
            for team in &TEAMS[..4] {
                m.made(m.bell(), *team, r, u64::MAX).unwrap();
                m.sell(m.bell(), *team, &[(r, 1000000)], &mut 0).unwrap();
            }
        }
        m.advance_to(m.tick() + 72000).unwrap();
        assert_eq!(m.price(r).unwrap().index, p);
    }
    let (mut m, r, _) = setup(DATA, 5);
    m.made(0, A, r, 999).unwrap();
    m.sell(0, A, &[(r, 999)], &mut 0).unwrap();
    m.advance_to(24000).unwrap();
    assert_eq!(m.price(r), Some(Price { index: 110, last_load: 40 }));
}

#[test]
fn release_and_stale_sales() {
    let (mut m, r, _) = setup(&hourly(), 4);
    m.advance_to(144000).unwrap();
    assert_eq!(m.quote(2, A, &[(r, 600)]).unwrap().coins, 2400);
    for team in &TEAMS[..2] {
        m.made(2, *team, r, 200).unwrap();
    }
    let mut wallet = 0;
    m.sell(2, A, &[(r, 99), (r, 501)], &mut wallet).unwrap();
    assert_eq!(wallet, 2560);
    m.sell(2, TEAMS[1], &[(r, 200)], &mut 0).unwrap();
    m.advance_to(216000).unwrap();
    assert_eq!(m.price(r), Some(Price { index: 115, last_load: 62 }));
    assert_eq!(m.flow(A, r).unwrap(), Flow::default());
    assert_eq!(m.advance_to(0), Err(Error::WrongBell));
    assert_eq!(m.sell(2, A, &[(r, 1)], &mut wallet), Err(Error::WrongBell));
    assert_eq!(m.made(2, A, r, 1), Err(Error::WrongBell));
    assert_eq!(m.quote(3, TEAMS[4], &[(r, 1)]), Err(Error::UnknownTeam));
    // Selling old stock before manufacturing cannot renew the premium.
    m.sell(3, A, &[(r, 200)], &mut wallet).unwrap();
    m.made(3, A, r, 200).unwrap();
    assert_eq!(m.quote(3, A, &[(r, 200)]).unwrap().coins, 800);
}

#[test]
fn cumulative_tail_across_items_duplicates_and_stalls() {
    let (mut m, r, ore) = setup(&hourly(), 4);
    let mut split = m.clone();
    let rows = [(r, 1000), (ore, 16000)];
    let quote = m.quote(0, A, &rows).unwrap();
    assert_eq!(m, split);
    assert_eq!(quote, Quote { coins: 8000, dust: 0, remaining: 0 });
    assert_eq!(m.sell(0, A, &rows, &mut 0).unwrap(), quote);
    let mut wallet = 0;
    for n in [999, 1, 1, 17, 112, 14870] {
        split.sell(0, A, &[(ore, n)], &mut wallet).unwrap();
    }
    for _ in 0..1000 {
        split.sell(0, A, &[(r, 1)], &mut wallet).unwrap();
    }
    assert_eq!(wallet, 8000);
    assert_eq!(m, split);
    assert_eq!(m.quote(0, TEAMS[1], &[(ore, 1)]).unwrap().remaining, 499900);
}

#[test]
fn failures_are_atomic() {
    let (mut m, r, ore) = setup(DATA, 4);
    m.made(0, A, r, u64::MAX).unwrap();
    let before = m.clone();
    assert_eq!(m.made(0, A, r, 1), Err(Error::Overflow));
    let zero = content().find_item("rock_oil").unwrap();
    let mut wallet = 0;
    for rows in [vec![], vec![(ore, 0)], vec![(r, 1), (zero, 1)], vec![(ItemId(u16::MAX), 1)]] {
        assert_eq!(m.sell(0, A, &rows, &mut wallet), Err(Error::InvalidSale));
    }
    for rows in [vec![(r, u64::MAX), (r, 1)], vec![(r, u64::MAX), (ore, u64::MAX)]] {
        assert_eq!(m.sell(0, A, &rows, &mut wallet), Err(Error::Overflow));
    }
    assert_eq!(wallet, 0);
    wallet = u64::MAX;
    assert_eq!(m.sell(0, A, &[(r, 1)], &mut wallet), Err(Error::Overflow));
    assert_eq!(wallet, u64::MAX);
    assert_eq!(m, before);
    m.sell(0, A, &[(r, u64::MAX)], &mut 0).unwrap();
    let before = m.clone();
    assert_eq!(m.sell(0, A, &[(r, 1)], &mut 0), Err(Error::Overflow));
    assert_eq!(m, before);
}

#[test]
fn rejects_bad_data_and_arbitrage() {
    let mut c = content();
    for (from, to) in [
        ("{", r#"{"step":10,"#),
        ("{", r#"{"bellMinutes":0,"#),
        ("{", r#"{"typo":1,"#),
        ("60", "101"),
        ("140", "201"),
        ("140", "99"),
        ("40, \"step", "101, \"step"),
        ("10,", "0,"),
        ("5000", "1000001"),
        ("20,\n", "100,\n"),
        ("cordage", "Bad"),
        ("rope", "rock_oil"),
        ("rope", "unknown"),
        ("rope", "brick"),
        ("cordage\", 200", "cordage\", 0"),
        ("cordage\", 200", "cordage\", 2"),
        ("1480", "0"),
        ("pitch", "wool"),
        ("pitch", "unknown"),
    ] {
        let bad = DATA.replacen(from, to, 1);
        assert_ne!(bad, DATA);
        assert_eq!(Rules::load(&c, &bad).err(), Some(Error::InvalidContent), "{to}");
    }
    for (from, to) in [("1880", "1879"), ("350", "400"), ("350", "349"), ("1480", "799")] {
        assert_eq!(Rules::load(&c, &DATA.replace(from, to)).err(), Some(Error::UnsafeConversion));
    }
    // A recyclable by-product appears only after multiple shop conversions.
    let slab = c.find_item("marble_slab").unwrap();
    let mut recycle = c.recipes.iter().find(|r| r.id == "touchstone").unwrap().clone();
    recycle.outputs.push((slab, 1));
    c.recipes.insert(0, recycle);
    assert_eq!(Rules::load(&c, DATA).err(), Some(Error::UnsafeConversion));
    c.recipes.remove(0);
    c.balance.insert("market_special_price_pct".into(), i64::MAX);
    assert_eq!(Rules::load(&c, DATA).err(), Some(Error::Overflow));
}

#[test]
fn ninety_nine_hundredths_survive_the_bell() {
    let data = hourly().replace("rope", "iron_ore").replace("\"step\": 10", "\"step\": 1");
    let (mut m, _, ore) = setup(&data, 4);
    for team in &TEAMS[..4] {
        m.made(0, *team, ore, 400).unwrap();
        m.sell(0, *team, &[(ore, 400)], &mut 0).unwrap();
    }
    m.advance_to(72000).unwrap();
    let mut w = 0;
    assert_eq!(m.sell(1, A, &[(ore, 1)], &mut w).unwrap().dust, 99);
    m.advance_to(216000).unwrap();
    m.made(3, A, ore, 1).unwrap();
    assert_eq!(m.sell(3, A, &[(ore, 1)], &mut w).unwrap().dust, 0);
    assert_eq!(w, 2);
}

fn simulation(count: usize, reload: bool) -> (Vec<u8>, Vec<u64>) {
    let c = content();
    let rope = c.find_item("rope").unwrap();
    let rules = Rules::load(&c, DATA).unwrap();
    let h = rules.bell_ticks();
    let mut m = Market::new(rules.clone(), &TEAMS[..count]).unwrap();
    let mut wallets = vec![0; count];
    let mut stock = 0;
    for b in 0..36 {
        let q = m.quota(rope).unwrap() as u64;
        let p = m.price(rope).unwrap().index;
        // Normal line, periodic stock release, five thousand units/hour
        // dumped continuously, idle seat, optional second normal line.
        stock += q;
        let release = if b % 6 == 5 { std::mem::take(&mut stock) } else { 0 };
        let dump = (b + 1) * 5000 / 3 - b * 5000 / 3;
        let roles = [(q, q), (q, release), (dump, dump), (0, 0), (q, q)];
        for (i, &(made, sold)) in roles[..count].iter().enumerate() {
            if made > 0 {
                m.made(b, TEAMS[i], rope, made).unwrap();
            }
            if sold > 0 {
                m.sell(b, TEAMS[i], &[(rope, sold)], &mut wallets[i]).unwrap();
            }
        }
        for tick in [b * h + h / 2 - 1, b * h + h / 2, (b + 1) * h - 1, (b + 1) * h] {
            m.advance_to(tick).unwrap();
            if reload {
                let copy = Market::load(rules.clone(), &m.save()).unwrap();
                assert_eq!(copy, m);
                m = copy;
            }
        }
        let next = m.price(rope).unwrap().index;
        assert!((60..=140).contains(&next));
        assert!((p - next).abs() <= 10);
        if b % 3 == 2 {
            // At most 20,000 base + 320 premium per hour. Only the
            // first 5,000 pay in full, the rest at one fifth.
            assert!(*wallets.iter().max().unwrap() <= 8064 * ((b + 1) / 3));
        }
    }
    assert_eq!(wallets[3], 0);
    assert!(wallets[2] > wallets[0]);
    (m.save(), wallets)
}

#[test]
fn twelve_hours_replay_exactly() {
    for count in [4, 5] {
        assert_eq!(simulation(count, false), simulation(count, true));
    }
}

#[test]
fn malformed_or_mismatched_saves_fail() {
    let c = content();
    let rules = Rules::load(&c, DATA).unwrap();
    let mut bytes = Market::new(rules.clone(), &TEAMS).unwrap().save();
    for end in 0..bytes.len() {
        assert!(Market::load(rules.clone(), &bytes[..end]).is_err());
    }
    assert!(Market::load(Rules::load(&c, &hourly()).unwrap(), &bytes).is_err());
    bytes.push(0);
    assert!(Market::load(rules.clone(), &bytes).is_err());
    bytes.pop();
    bytes[0] += 1;
    assert!(Market::load(rules, &bytes).is_err());
}

#[test]
fn negative_response_rounds_down_and_prices_follow_content() {
    let (mut m, r, _) = setup(&hourly().replace("\"step\": 10", "\"step\": 100"), 4);
    for team in &TEAMS[..4] {
        m.made(0, *team, r, 204).unwrap();
        m.sell(0, *team, &[(r, 200)], &mut 0).unwrap();
    }
    m.advance_to(72000).unwrap();
    assert_eq!(m.price(r), Some(Price { index: 99, last_load: 101 }));
    m.advance_to(u64::MAX).unwrap();
    assert_eq!(m.price(r).unwrap().index, 140);
    assert_eq!(m.quota(r), Some(200));
}

#[test]
fn prorated_allowance_and_fractional_tail_are_split_invariant() {
    let (mut m, r, ore) = setup(&DATA.replace("\"tail\": 20", "\"tail\": 17"), 4);
    m.advance_to(24000).unwrap();
    let mut wallets = [0; 2];
    let mut full = 0;
    for b in 1..=3 {
        let mut split = m.clone();
        let q = m.quote(b, A, &[(ore, 1)]).unwrap();
        full += q.remaining + 100;
        m.made(b, A, r, 200).unwrap();
        split.made(b, A, r, 200).unwrap();
        let all = m.sell(b, A, &[(ore, 1600), (r, 120)], &mut wallets[0]).unwrap();
        split.sell(b, A, &[(ore, 1600)], &mut wallets[1]).unwrap();
        for _ in 0..120 {
            split.sell(b, A, &[(r, 1)], &mut wallets[1]).unwrap();
        }
        assert_eq!(wallets[0], wallets[1]);
        assert_eq!(all.remaining, 0);
        assert_eq!(m, split);
        m.advance_to((b + 1) * 24000).unwrap();
    }
    assert_eq!(full, 500000);
}

#[test]
fn proposal_ten_hour_spot_trace() {
    let (mut m, r, _) = setup(&hourly(), 4);
    let mut wallets = [0; 4];
    // Replace the first order by an ordinary sale of the same units.
    let rows = [
        ([200; 4], [200; 4], 100, 100),
        ([400, 400, 200, 200], [400, 400, 200, 200], 150, 90),
        ([400; 4], [400; 4], 200, 80),
        ([400; 4], [400; 4], 200, 70),
        ([400, 0, 0, 0], [0; 4], 25, 80),
        ([0; 4], [0; 4], 0, 90),
        ([0; 4], [0; 4], 0, 100),
        ([0; 4], [0; 4], 0, 110),
        ([0; 4], [0; 4], 0, 120),
        ([200, 200, 0, 0], [600, 200, 0, 0], 62, 115),
    ];
    for (made, sold, last_load, index) in rows {
        for i in 0..4 {
            if made[i] > 0 {
                m.made(m.bell(), TEAMS[i], r, made[i]).unwrap();
            }
            if sold[i] > 0 {
                m.sell(m.bell(), TEAMS[i], &[(r, sold[i])], &mut wallets[i]).unwrap();
            }
        }
        m.advance_to(m.tick() + 72000).unwrap();
        assert_eq!(m.price(r), Some(Price { index, last_load }));
    }
    assert_eq!(wallets, [7680, 6080, 4320, 4320]);
}

#[test]
fn rejects_unpayable_peak_and_positional_data() {
    let mut c = content();
    let rope = c.find_item("rope").unwrap();
    c.items[usize::from(rope.0)].value = u32::MAX;
    let peak = hourly().replace("Minutes\":60", "Minutes\":1000000").replace("cordage\", 200", "cordage\", 1000000");
    assert_eq!(Rules::load(&c, &peak).err(), Some(Error::Overflow));
    assert_eq!(Rules::load(&c, "[20,60,140,40,10,5000,20,[],[]]").err(), Some(Error::InvalidContent));
}

#[test]
fn signed_batches_move_prices_once_and_never_earn_a_spot_premium() {
    let (mut m, rope, _) = setup(&hourly(), 4);
    m.advance_to(72000).unwrap();
    m.made(1, A, rope, 10).unwrap();
    m.batch(1, A, rope, 200, 200).unwrap();
    m.surrender(A, rope, 100).unwrap();
    assert_eq!(m.fresh(A, rope), 10);
    let mut m = Market::load(Rules::load(&content(), &hourly()).unwrap(), &m.save()).unwrap();
    let mut coins = 0;
    m.sell(1, A, &[(rope, 100)], &mut coins).unwrap();
    assert_eq!(coins, 404);
    assert_eq!(m.fresh(A, rope), 0);
    assert_eq!(m.flow(A, rope).unwrap(), Flow { made: 210, surrendered: 200 });
    let credit = m.order_credit(A, 877500).unwrap();
    assert_eq!(credit, m.settle(A, 877500).unwrap());
    assert_eq!(credit, 4596 + (8775 - 4596) / 5);
    m.advance_to(144000).unwrap();
    assert_eq!(m.price(rope).unwrap().last_load, 25);
}

#[test]
fn rejects_broken_commissions_and_untradeable_lots() {
    let c = content();
    for bad in [
        DATA.replace("1, 25]", "0, 25]"),
        DATA.replace("greatwood", "iron_hills"),
        DATA.replace("48,", "99999,"),
        DATA.replace("iron_axle", "broad_cutter"),
    ] {
        assert_eq!(Rules::load(&c, &bad).err(), Some(Error::InvalidContent));
    }
}

#[test]
fn the_two_save_sections_recover_the_same_book_as_the_standalone_format() {
    let (mut market, rope, _) = setup(DATA, 4);
    market.batch(0, A, rope, 18, 13).unwrap();
    market.surrender(A, rope, 9).unwrap();
    market.sell(0, A, &[(rope, 1)], &mut 0).unwrap();
    let rules = Rules::load(&content(), DATA).unwrap();
    let mut old = Market::load(rules, &market.save_totals()).unwrap();
    assert_eq!(old.fresh(A, rope), 8);
    assert!(old.restore_spot(vec![(A, rope, 19, 10)]).is_err());
    old.restore_spot(market.spot_rows()).unwrap();
    assert_eq!(old.fresh(A, rope), 4);
    assert_eq!(market, old);
}

#[test]
fn all_import_lots_have_a_trading_partner_and_all_calls_have_a_line() {
    let (market, _, _) = setup(DATA, 5);
    for team in TEAMS {
        let own = market.start_port(team).unwrap();
        assert!(TEAMS.iter().filter(|&&other| other != team).any(|&other| {
            let (item, n) = market.start_port(other).unwrap().export;
            item == own.import.0 && n >= own.import.1
        }));
    }
    let c = content();
    for call in &c.calls {
        assert!(market.price(call.wants).is_some());
    }
    for item in market.goods() {
        let output = market.quota(item).unwrap() as u64;
        let capacity = c
            .recipes
            .iter()
            .filter(|r| !r.machines.is_empty() && r.ticks > 0)
            .flat_map(|r| {
                r.outputs
                    .iter()
                    .filter(|o| o.0 == item)
                    .map(|o| (market.bell_ticks() / u64::from(r.ticks)) * u64::from(o.1))
            })
            .max()
            .unwrap();
        assert!(capacity >= output, "{}", c.item(item).unwrap().id);
    }
}
