use super::*;
use ff_base::{Bad, Reader, Wire};

const VERSION: u16 = 1;

impl Market {
    /// Standalone layout, no world section number. Listings follow content
    /// order, seats follow team ID. Tick determines bell and half exactly.
    pub fn save(&self) -> Vec<u8> {
        let mut out = Vec::new();
        VERSION.put(&mut out);
        out.extend(self.rules.content_hash);
        out.extend(self.rules.market_hash);
        self.rules.minutes.put(&mut out);
        self.tick.put(&mut out);
        for p in self.prices.values() {
            out.extend([p.index as u8, p.last_load as u8]);
        }
        (self.seats.len() as u8).put(&mut out);
        for (team, seat) in &self.seats {
            team.put(&mut out);
            out.extend(seat.gross.to_le_bytes());
            seat.dust.put(&mut out);
            for item in self.prices.keys() {
                let flow = seat.flows.get(item).copied().unwrap_or_default();
                flow.made.put(&mut out);
                flow.surrendered.put(&mut out);
            }
        }
        out
    }

    /// False for bytes written with other content or other tuning: those can't be read.
    pub fn fits(rules: &Rules, bytes: &[u8]) -> bool {
        let mut r = Reader::new(bytes);
        u16::get(&mut r) == Ok(VERSION)
            && r.array() == Ok(rules.content_hash)
            && r.array() == Ok(rules.market_hash)
            && u32::get(&mut r) == Ok(rules.minutes)
    }

    pub fn load(rules: Rules, bytes: &[u8]) -> Result<Self, Bad> {
        let mut r = Reader::new(bytes);
        if u16::get(&mut r)? != VERSION
            || r.array()? != rules.content_hash
            || r.array()? != rules.market_hash
            || u32::get(&mut r)? != rules.minutes
        {
            return Err(Bad::Value);
        }
        let tick = u64::get(&mut r)?;
        let mut prices = BTreeMap::new();
        for &item in rules.goods.keys() {
            let index = i128::from(r.byte()?);
            let last_load = i128::from(r.byte()?);
            if !(rules.low..=rules.high).contains(&index)
                || last_load > 200
                || (tick < rules.ticks && (index != 100 || last_load != 0))
            {
                return Err(Bad::Value);
            }
            prices.insert(item, Price { index, last_load });
        }
        let count = u8::get(&mut r)?;
        if !(4..=5).contains(&count) {
            return Err(Bad::Value);
        }
        let mut seats = BTreeMap::new();
        for _ in 0..count {
            let team = TeamId::get(&mut r)?;
            let gross = i128::from_le_bytes(r.array()?);
            let dust = u8::get(&mut r)?;
            if seats.keys().next_back().is_some_and(|&prev| prev >= team)
                || dust >= 100
                || gross < 0
                || rules.payable(gross, tick / rules.ticks).is_err()
            {
                return Err(Bad::Value);
            }
            let mut flows = BTreeMap::new();
            for &item in prices.keys() {
                let flow = Flow { made: u64::get(&mut r)?, surrendered: u64::get(&mut r)? };
                if flow != Flow::default() {
                    flows.insert(item, flow);
                }
            }
            seats.insert(team, Seat { gross, dust, flows });
        }
        r.end()?;
        Ok(Self { rules, tick, prices, seats })
    }
}
