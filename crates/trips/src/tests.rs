use crate::{Goods, Stage, Trips};
use ff_api::{PlayerId, Refusal, TripId};
use ff_base::Reader;
use ff_content::ItemId;

const COAL: ItemId = ItemId(1);
const SWORD: ItemId = ItemId(2);
const ADA: PlayerId = PlayerId(1);
const HOST: u64 = 9;

fn goods(list: &[(ItemId, u64)]) -> Goods {
    list.iter().copied().collect()
}

fn started() -> Trips {
    let mut trips = Trips::new(1);
    trips.start(4);
    trips
}

fn reread(trips: &Trips) -> Option<Trips> {
    let mut bytes = Vec::new();
    trips.write(&mut bytes);
    let mut r = Reader::new(&bytes);
    let back = Trips::read(&mut r).ok()?;
    r.end().ok()?;
    Some(back)
}

#[test]
fn what_comes_home_is_added_once() {
    let mut trips = started();
    let trip = trips.depart(ADA, HOST, goods(&[(SWORD, 1)])).unwrap();
    assert_eq!(trip, TripId { home: 1, epoch: 4, counter: 1 });
    assert_eq!(trips.to_open().count(), 1);
    assert_eq!(trips.depart(ADA, HOST, Goods::new()), Err(Refusal::Busy {}), "a body is in one world only");
    assert!(trips.opened(trip) && !trips.opened(trip));
    assert_eq!((trips.to_open().count(), trips.away(ADA).unwrap().stage), (0, Stage::Open {}));
    assert_eq!(trips.never_opened(trip), None, "it was opened");

    assert_eq!(trips.ended(trip, goods(&[(COAL, 90)])), Some(ADA));
    assert_eq!(trips.ended(trip, goods(&[(COAL, 90)])), None);
    assert_eq!(trips.parcel(ADA), Some(&goods(&[(COAL, 90)])));
    assert_eq!((trips.count(COAL), trips.count(SWORD)), (90, 0));
}

#[test]
fn a_parcel_waits_for_room() {
    let mut trips = started();
    let trip = trips.depart(ADA, HOST, Goods::new()).unwrap();
    trips.ended(trip, goods(&[(COAL, 90), (SWORD, 1)]));
    trips.collect(ADA, |item, n| if item == COAL { 50 } else { n });
    assert_eq!(trips.parcel(ADA), Some(&goods(&[(COAL, 40)])));
    let next = trips.depart(ADA, HOST, Goods::new()).expect("the next trip can start right after");
    trips.ended(next, goods(&[(COAL, 1)]));
    assert_eq!(trips.parcel(ADA), Some(&goods(&[(COAL, 41)])), "nothing pushes out what waits");
    trips.collect(ADA, |_, n| n);
    assert_eq!(trips.parcel(ADA), None);
}

#[test]
fn a_trip_that_never_opened_gives_everything_back() {
    let mut trips = started();
    let trip = trips.depart(ADA, HOST, goods(&[(SWORD, 1)])).unwrap();
    assert_eq!(trips.never_opened(trip), Some(ADA));
    assert_eq!(trips.never_opened(trip), None);
    assert_eq!(trips.parcel(ADA), Some(&goods(&[(SWORD, 1)])));
}

#[test]
fn nobody_leaves_without_an_epoch_or_to_their_own_world() {
    assert_eq!(Trips::new(1).depart(ADA, HOST, Goods::new()), Err(Refusal::NotPossibleHere {}));
    assert_eq!(started().depart(ADA, 1, Goods::new()), Err(Refusal::NotPossibleHere {}));
    let mut trips = started();
    trips.depart(ADA, HOST, Goods::new()).unwrap();
    trips.start(4);
    let next = trips.depart(PlayerId(2), HOST, Goods::new()).unwrap();
    assert_eq!(next.counter, 2, "the same epoch again starts no new count");
}

#[test]
fn a_save_that_cannot_be_is_refused() {
    let mut good = started();
    good.depart(ADA, HOST, goods(&[(SWORD, 1)])).unwrap();
    good.start(5);
    let two = good.depart(PlayerId(2), HOST, Goods::new()).unwrap();
    assert_eq!(reread(&good), Some(good.clone()));
    let bad: [fn(&mut Trips); 10] = [
        |t| t.away.get_mut(&ADA).unwrap().trip.epoch = 0,
        |t| t.away.get_mut(&ADA).unwrap().trip.counter = u32::MAX,
        |t| t.epoch = u32::MAX,
        |t| t.away.get_mut(&ADA).unwrap().trip = t.away[&PlayerId(2)].trip,
        |t| t.away.get_mut(&ADA).unwrap().trip.home = 3,
        |t| t.away.get_mut(&ADA).unwrap().trip.epoch = 6,
        |t| t.away.get_mut(&ADA).unwrap().host = 1,
        |t| t.counter = 0,
        |t| t.counter = u32::MAX,
        |t| drop(t.parcels.insert(ADA, Goods::new())),
    ];
    for (n, change) in bad.iter().enumerate() {
        let mut trips = good.clone();
        change(&mut trips);
        assert_eq!(reread(&trips), None, "{n}");
    }
    assert_eq!(two.epoch, 5);
}
