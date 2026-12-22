//! The test map with everything that the second stage digs out, grows and pumps.

use ff_content::Content;
use ff_terrain::{Map, Pack, PackDeposit};

/// Metres east and north of the middle of the first site.
const MORE: [(&str, i32, i32); 13] = [
    ("iron_ore_vein", -80, 100),
    ("limestone_vein", -40, 100),
    ("barley_field", 0, 100),
    ("coal_vein", 40, 100),
    ("tin_ore_vein", 80, 100),
    ("oak_log_grove", -80, -100),
    ("lead_ore_vein", -40, -100),
    ("hide_pasture", 0, -100),
    ("oak_log_grove", 40, -100),
    ("copper_ore_vein", 80, -100),
    ("water_spring", -80, 130),
    ("water_spring", -40, 130),
    ("water_spring", 0, 130),
];

pub fn two_stages(content: &Content) -> Result<Map, String> {
    let mut pack = Pack::read(&Map::test_map(content).to_pack()).map_err(|e| format!("{e}"))?;
    let (x0, z0) = pack.sites.first().map(|s| (s.x, s.z)).ok_or("the test map has no site")?;
    for (name, x, z) in MORE {
        let number = pack.resources.iter().position(|r| r == name).unwrap_or_else(|| {
            pack.resources.push(name.into());
            pack.resources.len() - 1
        });
        let (x, z) = (x0 + x * 1000, z0 + z * 1000);
        pack.deposits.push(PackDeposit { resource: number as u16, purity_pct: 100, site: 0, x, z });
    }
    Map::new(content, pack).map_err(|e| format!("{e}"))
}
