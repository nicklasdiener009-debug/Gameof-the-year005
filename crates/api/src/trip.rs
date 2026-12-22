use ff_base::wire_struct;

wire_struct! {
    /// One player's way to another world and back, see "Trips" in docs/plan/INTERFACES.md.
    /// Given out by the home world, never twice: the epoch rises with every start of its
    /// server, and the counter within it.
    #[derive(Copy, PartialOrd, Ord)]
    pub struct TripId { pub home: u64, pub epoch: u32, pub counter: u32 }
}
