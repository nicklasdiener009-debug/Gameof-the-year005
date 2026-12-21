//! Bringing a state forward with a log.

use crate::{Error, Head, Log, Record, State};
use ff_base::StateHash;
use std::fmt;

/// The first step at which a replay had another state than the server.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Difference {
    pub step: u64,
    pub logged: StateHash,
    pub replayed: StateHash,
}

impl fmt::Display for Difference {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let Self { step, logged, replayed } = self;
        write!(f, "the replay differs at step {step}: the server had {logged}, the replay has {replayed}")
    }
}

/// Replays `log` on a state that was just loaded from the save with this head. With
/// `until`, stops at the start of that step, before its commands.
///
/// Goes on after a difference, and returns the first one.
pub fn replay<S: State>(
    state: &mut S,
    save: &Head,
    log: &Log,
    until: Option<u64>,
) -> Result<Option<Difference>, Error> {
    belongs_to(save, log)?;
    let mut run = Replay::new(save);
    run.log(state, log, until)?;
    if let Some(step) = until {
        advance_to(state, step)?;
    }
    Ok(run.differs)
}

pub(crate) fn belongs_to(save: &Head, log: &Log) -> Result<(), Error> {
    if save.hash == log.head.state {
        Ok(())
    } else {
        Err(Error::OtherSave { save: save.hash, log: log.head.state })
    }
}

pub(crate) struct Replay {
    /// The hash of the save, as long as nothing has happened since. An upgraded state has
    /// another hash than its file; that is no difference.
    saved: Option<(u64, StateHash)>,
    pub differs: Option<Difference>,
}

impl Replay {
    pub fn new(save: &Head) -> Self {
        Self { saved: Some((save.step, save.hash)), differs: None }
    }

    /// Logs of one world are given one after the other, the first one starts at the save.
    pub fn log<S: State>(&mut self, state: &mut S, log: &Log, until: Option<u64>) -> Result<(), Error> {
        for record in &log.records {
            let (Record::Command { step, .. } | Record::Hash { step, .. }) = *record else { continue };
            if until.is_some_and(|u| step > u || (step == u && matches!(record, Record::Command { .. }))) {
                break;
            }
            if let Record::Hash { hash, .. } = *record {
                if self.saved == Some((step, hash)) && state.step() == step {
                    continue;
                }
            }
            if state.step() != step {
                self.saved = None;
                advance_to(state, step)?;
            }
            match *record {
                Record::Command { bytes: [], .. } => {}
                Record::Command { bytes, .. } => {
                    self.saved = None;
                    state.apply(bytes);
                }
                Record::Hash { hash: logged, .. } if self.differs.is_none() => {
                    let replayed = crate::hash_sections(&state.sections());
                    self.differs = (replayed != logged).then_some(Difference { step, logged, replayed });
                }
                _ => {}
            }
        }
        Ok(())
    }
}

/// Computes steps until the state is at the start of `step`.
pub(crate) fn advance_to<S: State>(state: &mut S, step: u64) -> Result<(), Error> {
    while state.step() < step {
        let before = state.step();
        state.advance();
        if state.step() != before + 1 {
            break;
        }
    }
    if state.step() == step {
        Ok(())
    } else {
        Err(Error::StepsDoNotFit { state: state.step(), record: step })
    }
}
