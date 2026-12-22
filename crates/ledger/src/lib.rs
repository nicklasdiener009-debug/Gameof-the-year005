//! Records who is away with what. The judge of every trip, see "Trips" in
//! docs/plan/INTERFACES.md.
//!
//! [`Book`] holds the lines and the rules, without disk or network. [`Ledger`] writes every
//! change into two journals on different disks before anybody hears the answer, and reads
//! them back after a crash. The journal is the truth: the lines are what comes out when all
//! its entries are carried out again.

mod book;
mod journal;

pub use book::{Asker, Book, Change, Last};
pub use journal::{Ledger, OpenError, Repaired};

#[cfg(test)]
mod tests;
