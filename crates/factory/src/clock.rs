//! Who has to act at which tick.

pub const NEVER: u64 = u64::MAX;
const WHEEL: u64 = 1024;

/// A node sleeps until its wake tick. Waking too early is harmless: acting without
/// anything to do changes nothing. So none of this is part of the state.
#[derive(Clone, Default)]
pub struct Clock {
    pub now: u64,
    /// Next wake tick of each node.
    wake: Vec<u64>,
    /// Nodes by wake tick modulo its length; empty until the first call. Entries whose
    /// node has another wake tick by now are out of date and skipped.
    wheel: Vec<Vec<u32>>,
}

impl Clock {
    /// Wakes `node` at `at`, or earlier if it is already going to be woken earlier.
    pub fn call(&mut self, node: u32, at: u64) {
        if at == NEVER {
            return;
        }
        if self.wheel.is_empty() {
            self.wheel.resize(WHEEL as usize, vec![]);
        }
        let n = node as usize;
        if n >= self.wake.len() {
            self.wake.resize(n + 1, NEVER);
        }
        let at = at.clamp(self.now + 1, self.now + WHEEL - 1);
        if at < self.wake[n] {
            self.wake[n] = at;
            self.wheel[(at % WHEEL) as usize].push(node);
        }
    }

    /// Goes one tick on and gives out the list of who may be due. Hand it back with `end`.
    pub fn begin(&mut self) -> Vec<u32> {
        self.now += 1;
        self.wheel.get_mut((self.now % WHEEL) as usize).map(std::mem::take).unwrap_or_default()
    }

    /// Is this node from the list really due? True only once per tick.
    pub fn due(&mut self, node: u32) -> bool {
        let wake = &mut self.wake[node as usize];
        let due = *wake == self.now;
        if due {
            *wake = NEVER;
        }
        due
    }

    /// Nobody can be called into the current tick, so the slot is still empty.
    pub fn end(&mut self, mut list: Vec<u32>) {
        list.clear();
        if let Some(slot) = self.wheel.get_mut((self.now % WHEEL) as usize) {
            *slot = list;
        }
    }
}
