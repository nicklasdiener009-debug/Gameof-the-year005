//! Two clients sign, make and hand in one order on the server. Only the
//! network clock is simulated, so we can play a whole bell in a test.
#[path = "common/clocked.rs"]
mod clocked;
mod common;
use common::*;
use ff_api::{PlayerCommand as P, Refusal, TeamId};

#[test]
fn two_players_share_the_import_lot_and_only_one_can_finish() {
    let mut c = easy_content();
    for machine in &mut c.machines {
        machine.build_cost.clear();
    }
    let plank = c.find_item("plank").unwrap();
    // Only one starter line. Leave its follow-up available.
    for id in ["brick", "rope", "gearbox", "steel_plate"] {
        let item = c.find_item(id).unwrap();
        for r in &mut c.recipes {
            if !r.machines.is_empty() {
                r.outputs.retain(|(i, _)| *i != item);
            }
        }
    }
    let mut s = Stage::with("wharf", REAL, c).on_the_clock();
    let (a, b) = (s.join("Ada", 0), s.join("Bo", 0));
    let at = s.players[a].client.me().pos;
    let hall = s.build(a, s.players[a].placing("market_hall", at.x + 10000, at.z));
    let bench = s.build(b, s.players[b].placing("shaping_bench", at.x - 6000, at.z));
    s.until(10, "private order", |s| [a, b].iter().all(|&p| s.players[p].client.progress().order.is_some()));
    let order = s.players[b].client.progress().order.clone().unwrap();
    assert_eq!(order.item, plank);
    let team = TeamId(0);
    let port = s.server().game().world.port(team).unwrap();
    let import = s.content.item(port.import.0).unwrap().id.clone();
    for p in [a, b] {
        s.conjure(p, &["plank", "oak_log", &import]);
    }
    let accept = P::AcceptOrder { market: hall, item: plank };
    s.act(a, accept.clone());
    assert_eq!(s.attempt(b, accept), Err(Refusal::Busy {}));
    let deliver = |amount| P::DeliverOrder { market: hall, item: plank, amount };
    assert_eq!(s.attempt(b, deliver(1)), Err(Refusal::NotEnoughItems {}));
    for p in [a, b] {
        s.act(p, P::Sell { market: hall, item: port.import.0, amount: port.import.1 / 2 });
    }
    assert_eq!(s.server().game().world.book(team).unwrap().imported, port.import.1);
    s.act(b, P::SetRecipe { entity: bench, recipe: s.content.find_recipe("plank") });
    let feed = |s: &mut Stage| s.act(b, s.players[b].put(bench, "oak_log", 16));
    feed(&mut s);
    s.until(100, "first batch", |s| {
        s.players[a].client.progress().order.as_ref().is_some_and(|o| o.ready >= order.first)
    });
    s.act(a, deliver(order.first as u32));
    s.until(610, "second half", |s| s.players[b].client.progress().order.as_ref().is_some_and(|o| o.second));
    assert_eq!(s.attempt(a, deliver(1)), Err(Refusal::NotEnoughItems {}));
    feed(&mut s);
    let rest = order.need - order.first;
    s.until(100, "new batch", |s| s.players[b].client.progress().order.as_ref().is_some_and(|o| o.ready >= rest));
    let before = s.players[b].client.progress().coins;
    let export = s.content.item(port.export.0).unwrap().id.clone();
    let stock = s.players[b].has(&export);
    let parts =
        |s: &Stage| s.content.parts.iter().map(|p| s.players[b].has(&s.content.item(p.item).unwrap().id)).sum::<u32>();
    let tools = parts(&s);
    s.act(b, deliver(rest as u32));
    assert!(s.attempt(a, deliver(1)).is_err());
    s.until(10, "one payment", |s| {
        [a, b].iter().all(|&p| s.players[p].client.progress().coins == before + order.coins)
    });
    let spent = if port.export.0 == plank { rest as u32 } else { 0 };
    s.until(10, "export and import reward", |s| {
        s.players[b].has(&export) == stock - spent + port.export.1 && parts(s) == tools + 4
    });
    let world = &s.server().game().world;
    assert_eq!(world.book(team).unwrap().paid, order.coins);
    assert!(world.imbalance().is_empty());
    let cog = s.content.find_item("cog_wheel").unwrap();
    s.until(610, "next commission", |s| s.players[a].client.progress().order.as_ref().is_some_and(|o| o.item == cog));
    assert_eq!(s.server().game().world.order(team).unwrap().rate, 165);
}

#[test]
fn rival_regions_can_exchange_their_import_lots_at_the_yards() {
    use ff_api::{Barter, RouteStop, Stack};
    let mut s = Stage::clocked("regions");
    let (a, b) = (s.join("Ada", 0), s.join("Bo", 1));
    let yard = |s: &mut Stage, p: usize| {
        let at = s.players[p].client.me().pos;
        build_paid(s, p, "cart_stop", at.x, at.z + 14_000)
    };
    let (mine, theirs) = (yard(&mut s, a), yard(&mut s, b));
    let port = |team| s.server().game().world.port(TeamId(team)).unwrap();
    let (west, east) = (port(0), port(1));
    let lot = |(item, amount)| Stack { item, amount };
    let offer = Barter { give: lot(west.import), want: lot(east.import) };
    let stock = |s: &mut Stage, p: usize, yard, export: (ff_content::ItemId, u32), lot: Stack| {
        assert_eq!(export.0, lot.item);
        assert!(export.1 >= lot.amount);
        let id = s.content.item(lot.item).unwrap().id.clone();
        s.conjure(p, &[&id]);
        s.act(p, s.players[p].put(yard, &id, lot.amount));
        id
    };
    let outgoing = stock(&mut s, a, mine, west.export, offer.want);
    let incoming = stock(&mut s, b, theirs, east.export, offer.give);
    s.act(b, P::OfferTrade { yard: theirs, offer: Some(offer) });
    s.until(10, "regional offer", |s| s.players[a].client.offers().get(&theirs).is_some_and(|o| o.barter == offer));
    let stop = |yard, load, only| RouteStop { yard, load, only, via: vec![], wait: None };
    let stops = vec![
        stop(mine, true, Some(offer.want.item)),
        stop(theirs, false, None),
        stop(mine, false, Some(offer.give.item)),
    ];
    s.act(a, P::SetRoute { route: None, stops });
    let route = s.server().game().world.carts().routes().next().unwrap().0;
    s.conjure(a, &["goods_cart", "rope"]);
    s.act(a, P::AssignCart { route, kind: s.content.find_transport("cart").unwrap() });
    s.until(500, "both lots home", |s| {
        s.players[a].inside(mine, &incoming) == offer.give.amount
            && s.players[b].inside(theirs, &outgoing) == offer.want.amount
    });
    assert_eq!((s.players[a].inside(mine, &outgoing), s.players[b].inside(theirs, &incoming)), (0, 0));
    let w = &s.server().game().world;
    for team in [TeamId(0), TeamId(1)] {
        assert_eq!(w.progress().team(team).unwrap().coins(), 0);
        assert!(w.market_view(team).goods.iter().all(|g| g.fresh == 0));
    }
    assert!(w.imbalance().is_empty());
}
