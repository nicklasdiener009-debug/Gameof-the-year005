//! Voices. They only pass through: nothing here looks into the sound, keeps it or writes it down.
//! The own team hears each other everywhere on this server. Others hear who is near, and only if
//! both sides have let other people in.

use crate::server::{Client, Server};
use ff_base::STEPS_PER_SECOND;
use ff_net::ConnectionId;
use ff_protocol::ServerMessage;

/// Others are heard from so near.
const NEAR_MM: u64 = 40_000;
/// 25 pieces a second are said. A few more are let through, and so many at once after a gap.
const EVERY_STEPS: u64 = STEPS_PER_SECOND / 30;
const AT_ONCE_STEPS: u64 = 40 * EVERY_STEPS;
/// Whoever was silent for so long doesn't count as somebody who speaks.
const SPOKE_STEPS: u64 = STEPS_PER_SECOND / 2;
/// So many can be heard at the same time, and strangers only while fewer than the second speak.
/// It bounds what voices cost on the line of somebody who listens.
const AT_ONCE: usize = 5;
const OTHERS_AT_ONCE: usize = 3;
/// The name comes with the first pieces, because one can get lost, and then once in so many.
const NAMED_FIRST: u32 = 3;
const NAMED_EVERY: u32 = 25;

/// One connection's part in it.
pub struct Voice {
    /// The step up to which what was said is paid for.
    paid_to: u64,
    team: bool,
    others: bool,
    /// Whom this one hears, and the step of their last piece.
    heard: Vec<(ConnectionId, u64)>,
    /// Pieces since the last silence, and the step of the last one.
    said: u32,
    last: u64,
}

impl Default for Voice {
    fn default() -> Self {
        Self { paid_to: 0, team: true, others: false, heard: vec![], said: 0, last: 0 }
    }
}

impl Voice {
    pub fn hears(&mut self, team: bool, others: bool) {
        (self.team, self.others) = (team, others);
    }

    fn may(&mut self, now: u64) -> bool {
        let from = self.paid_to.max(now);
        let may = from < now + AT_ONCE_STEPS;
        if may {
            self.paid_to = from + EVERY_STEPS;
        }
        may
    }

    /// Whether there is room for this voice beside those that are heard already.
    fn room(&mut self, from: ConnectionId, mate: bool, now: u64) -> bool {
        self.heard.retain(|(_, last)| last + SPOKE_STEPS > now);
        if let Some(known) = self.heard.iter_mut().find(|(id, _)| *id == from) {
            known.1 = now;
            return true;
        }
        let room = self.heard.len() < if mate { AT_ONCE } else { OTHERS_AT_ONCE };
        if room {
            self.heard.push((from, now));
        }
        room
    }
}

impl Server {
    /// `now`: the step of the home world, the one clock for all places.
    pub(crate) fn speaks(&mut self, id: ConnectionId, number: u16, sound: &[u8], now: u64) {
        let Some(Client::Playing(guest)) = self.clients.get_mut(&id) else { return };
        if !guest.voice.may(now) {
            return;
        }
        let voice = &mut guest.voice;
        // The first after a silence tell the name again.
        voice.said = if voice.last + SPOKE_STEPS < now { 0 } else { voice.said + 1 };
        voice.last = now;
        let said = voice.said;
        let named = said < NAMED_FIRST || said.is_multiple_of(NAMED_EVERY);
        let name = if named { guest.name.clone() } else { String::new() };
        let (player, team, at, open) = (guest.player, guest.team, guest.at, guest.voice.others);
        let place = match at {
            None => Some(&self.home),
            Some(round) => self.rounds.places.get(&round),
        };
        let Some(place) = place else { return };
        let stands = |player| place.game.world.players().get(player).map(|p| p.pos);
        let from = stands(player);
        let mut to = vec![];
        for (other, client) in &mut self.clients {
            let Client::Playing(listener) = client else { continue };
            if *other == id {
                continue;
            }
            let (mate, here) = (listener.team == team, listener.at == at);
            let near = || from.zip(stands(listener.player)).is_some_and(|(a, b)| a.within(b, NEAR_MM));
            let wanted = match mate {
                true => listener.voice.team,
                false => open && listener.voice.others && here && near(),
            };
            if wanted && listener.voice.room(id, mate, now) {
                to.push((*other, mate, here));
            }
        }
        for (other, mate, here) in to {
            let voice = ServerMessage::Voice { player, here, mate, number, name: name.clone(), sound: sound.to_vec() };
            self.send(other, &voice);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn nobody_says_more_than_a_voice_needs() {
        let mut voice = Voice::default();
        // What was held up may come at once, and then 30 a second.
        assert_eq!((0..200).filter(|_| voice.may(600)).count(), 40);
        let second = (601..=600 + STEPS_PER_SECOND).flat_map(|step| [step; 5]);
        assert_eq!(second.filter(|step| voice.may(*step)).count(), 30);
    }
}
