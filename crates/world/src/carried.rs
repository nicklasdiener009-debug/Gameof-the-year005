//! The pieces of gear that are between worlds. The goods of a trip are judged by the ledger; so are the pieces, which
//! the server writes into the same list. This is where a world keeps them between the command that brings the list and
//! the one that moves the player.

use crate::gear::Piece;
use crate::World;
use ff_api::{Refusal, TripId};
use ff_base::wire_struct;

wire_struct! {
    #[derive(Default)]
    pub struct Carried {
        /// At home: what the trip took along, and is no longer there when it ends.
        pub took: Vec<Piece>,
        /// What arrives here, or goes home from here.
        pub pieces: Vec<Piece>,
    }
}

impl World {
    /// What goes home with a trip that is over on this world.
    pub fn carried_pieces(&self, trip: TripId) -> &[Piece] {
        self.carried.get(&trip).map_or(&[], |c| c.pieces.as_slice())
    }

    pub(crate) fn carry_pieces(&mut self, trip: TripId, took: &[Piece], pieces: &[Piece]) -> Result<(), Refusal> {
        // At home only somebody who is away can come back.
        let here = self.travel.as_ref().is_none_or(|t| t.trips.travellers().any(|(_, a)| a.trip == trip));
        if here && !(took.is_empty() && pieces.is_empty()) {
            self.carried.insert(trip, Carried { took: took.to_vec(), pieces: pieces.to_vec() });
        }
        Ok(())
    }
}
