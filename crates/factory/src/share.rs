//! How much of its time a machine works. Only for showing: it is no part of the state, and a
//! site that has been loaded starts to count anew.

/// Ticks counted together: 10 seconds.
const PART: u64 = 200;
/// The one that is under way and the six before it: always the whole last minute.
const PARTS: u64 = 7;

/// Written only when the machine starts or stops, so a machine that goes on working, or goes on
/// standing still, costs nothing.
#[derive(Clone, Copy, Default)]
pub struct Share {
    busy: bool,
    /// Ticks at work in each part, by its number modulo `PARTS`.
    worked: [u8; PARTS as usize],
    /// The tick at which counting began, and up to which `worked` is right.
    from: u64,
    upto: u64,
}

impl Share {
    pub fn starting(now: u64) -> Self {
        Self { from: now, upto: now, ..Self::default() }
    }

    /// From now on it works, or doesn't.
    pub fn set(&mut self, now: u64, busy: bool) {
        if busy != self.busy {
            self.count(now);
            self.busy = busy;
        }
    }

    fn count(&mut self, now: u64) {
        let (old, new) = (self.upto / PART, now / PART);
        for part in old.max(new.saturating_sub(PARTS - 1))..=new {
            let worked = &mut self.worked[(part % PARTS) as usize];
            if part > old {
                *worked = 0;
            }
            if self.busy {
                *worked += (now.min((part + 1) * PART) - self.upto.max(part * PART)) as u8;
            }
        }
        self.upto = now;
    }

    /// Percent of the last 60 to 70 seconds, or of the time since counting began if that is
    /// less; rounded down, so 100 means without any pause. `None` in the very first tick.
    pub fn percent(mut self, now: u64) -> Option<u8> {
        self.count(now);
        let begin = (now / PART).saturating_sub(PARTS - 1) * PART;
        let worked: u64 = self.worked.iter().map(|w| u64::from(*w)).sum();
        (worked * 100).checked_div(now - self.from.max(begin)).map(|p| p as u8)
    }
}
