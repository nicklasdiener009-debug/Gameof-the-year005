//! A small stand-in for the world: chance, letters under way, sites that work by
//! themselves, and commands that change all of it.
#![allow(dead_code)]

use ff_base::{Bad, Rng, Wire};
use ff_save::{Head, Section, State};
use std::collections::BTreeMap;

pub const WORLD: u64 = 77;
pub const BUILD: [u8; 20] = [9; 20];
pub const CONTENT: [u8; 32] = [4; 32];
/// Section numbers that the real world never uses, so upgrades of its sections leave the
/// stand-in alone. The file in `tests/saves/container` is older and has 1 and 2.
pub const CORE: u32 = 1001;
pub const SITE: u32 = 1002;

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Toy {
    pub step: u64,
    /// How many commands it has carried out.
    pub applied: u64,
    pub rng: Rng,
    pub letters: BTreeMap<u64, Vec<u32>>,
    pub sites: Vec<Vec<u32>>,
    /// Makes one step go wrong, to test what a difference looks like. Not saved.
    pub slip_at: Option<u64>,
}

impl Toy {
    pub fn new(sites: usize, size: usize) -> Self {
        Self {
            step: 0,
            applied: 0,
            rng: Rng::new(5, "toy"),
            letters: BTreeMap::new(),
            sites: vec![vec![1; size]; sites],
            slip_at: None,
        }
    }

    pub fn load(_: Head, sections: Vec<Section>) -> Result<Self, Bad> {
        let mut parts = sections.iter();
        let core = parts.next().filter(|s| [1, CORE].contains(&s.id)).ok_or(Bad::Short)?;
        let ((step, applied, rng), letters) = Wire::from_bytes(&core.bytes)?;
        let sites = parts.map(|s| Vec::from_bytes(&s.bytes)).collect::<Result<_, _>>()?;
        Ok(Self { step, applied, rng, letters, sites, slip_at: None })
    }

    pub fn head(&self) -> Head {
        Head::new(self.step, WORLD, CONTENT, &self.sections())
    }

    /// The world that never stopped: these commands, then on to `step`.
    pub fn straight(mut self, commands: &[(u64, Vec<u8>)], step: u64) -> Self {
        for (at, bytes) in commands {
            while self.step < *at {
                self.advance();
            }
            self.apply(bytes);
        }
        while self.step < step {
            self.advance();
        }
        self
    }
}

impl State for Toy {
    fn step(&self) -> u64 {
        self.step
    }

    fn sections(&self) -> Vec<Section> {
        let core = ((self.step, self.applied, self.rng.clone()), self.letters.clone()).to_bytes();
        let mut all = vec![Section { id: CORE, instance: 0, version: 1, bytes: core }];
        for (i, site) in self.sites.iter().enumerate() {
            all.push(Section { id: SITE, instance: i as u32, version: 1, bytes: site.to_bytes() });
        }
        all
    }

    fn apply(&mut self, command: &[u8]) {
        self.applied += 1;
        for &b in command {
            self.letters.entry(self.step + 1 + u64::from(b % 40)).or_default().push(u32::from(b) + 1);
        }
    }

    fn advance(&mut self) {
        self.step += 1;
        let mut work = self.letters.remove(&self.step).unwrap_or_default();
        if self.step.is_multiple_of(3) || self.slip_at == Some(self.step) {
            work.push(7);
        }
        for amount in work {
            let site = self.rng.below(self.sites.len() as u64) as usize;
            let place = self.rng.below(self.sites[site].len() as u64) as usize;
            let machine = &mut self.sites[site][place];
            *machine = machine.wrapping_mul(31).wrapping_add(amount);
        }
    }
}
