use super::*;
use ff_base::{Bad, Reader, Wire};

const VERSION: u16 = 2;

impl Market {
    /// Standalone layout, no world section number. Listings follow content
    /// order, seats follow team ID. Tick determines bell and half exactly.
    pub fn save(&self) -> Vec<u8> {
        self.encode(VERSION)
    }

    /// The original world market section. The wharf section separately
    /// keeps the split between ordinary sales and orders.
    pub fn save_totals(&self) -> Vec<u8> {
        self.encode(1)
    }

    fn encode(&self, version: u16) -> Vec<u8> {
        let mut out = Vec::new();
        version.put(&mut out);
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
                if version == 1 {
                    continue;
                }
                let spot = seat.spot.get(item).copied().unwrap_or_default();
                spot.made.put(&mut out);
                spot.surrendered.put(&mut out);
            }
        }
        out
    }

    /// Only rows for which the old totals cannot recover the spot counts.
    pub fn spot_rows(&self) -> Vec<(TeamId, ItemId, u64, u64)> {
        let mut rows = Vec::new();
        for (&team, seat) in &self.seats {
            for (&item, &total) in &seat.flows {
                let spot = seat.spot.get(&item).copied().unwrap_or_default();
                if spot != total {
                    rows.push((team, item, spot.made, spot.surrendered));
                }
            }
        }
        rows
    }

    pub fn restore_spot(&mut self, rows: Vec<(TeamId, ItemId, u64, u64)>) -> Result<(), Bad> {
        let mut prev = None;
        for (team, item, made, surrendered) in rows {
            let seat = self.seats.get_mut(&team).ok_or(Bad::Value)?;
            let total = seat.flows.get(&item).ok_or(Bad::Value)?;
            if made > total.made || surrendered > total.surrendered || prev >= Some((team, item)) {
                return Err(Bad::Value);
            }
            prev = Some((team, item));
            if made == 0 && surrendered == 0 {
                seat.spot.remove(&item);
            } else {
                seat.spot.insert(item, Flow { made, surrendered });
            }
        }
        Ok(())
    }

    /// False for bytes written with other content or other tuning: those can't be read.
    pub fn fits(rules: &Rules, bytes: &[u8]) -> bool {
        let mut r = Reader::new(bytes);
        matches!(u16::get(&mut r), Ok(1 | VERSION))
            && r.array() == Ok(rules.content_hash)
            && r.array() == Ok(rules.market_hash)
            && u32::get(&mut r) == Ok(rules.minutes)
    }

    pub fn load(rules: Rules, bytes: &[u8]) -> Result<Self, Bad> {
        let mut r = Reader::new(bytes);
        let version = u16::get(&mut r)?;
        if !matches!(version, 1 | VERSION)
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
            let mut spot = BTreeMap::new();
            for &item in prices.keys() {
                let flow = Flow { made: u64::get(&mut r)?, surrendered: u64::get(&mut r)? };
                let loose =
                    if version == 1 { flow } else { Flow { made: u64::get(&mut r)?, surrendered: u64::get(&mut r)? } };
                if loose.made > flow.made || loose.surrendered > flow.surrendered {
                    return Err(Bad::Value);
                }
                if loose != Flow::default() {
                    spot.insert(item, loose);
                }
                if flow != Flow::default() {
                    flows.insert(item, flow);
                }
            }
            seats.insert(team, Seat { gross, dust, flows, spot });
        }
        r.end()?;
        Ok(Self { rules, tick, prices, seats })
    }
}
