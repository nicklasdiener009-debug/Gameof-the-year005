//! What only a machine makes: the two set one up of each sort, keep its mill
//! fed, and carry goods in and out by hand.

use super::*;

pub struct Shop {
    machine: EntityId,
    mill: EntityId,
}

/// Where the next workshop goes, from the start.
const SITES: [(i32, i32); 8] = [(0, 30), (35, 30), (-35, 30), (35, -5), (-35, -5), (35, 65), (-35, 65), (0, 65)];

impl Two {
    fn shop(&mut self, who: usize, machine: &str) -> (EntityId, EntityId) {
        if let Some(shop) = self.shops.get(machine) {
            return (shop.machine, shop.mill);
        }
        let (x, z) = SITES[self.shops.len()];
        let at = self.home.plus(Pos::new(x * 1000, 0, z * 1000));
        let new = self.driven(who, machine, at);
        let mill = *self.put.keys().next_back().unwrap();
        self.shops.insert(machine.to_string(), Shop { machine: new, mill });
        (new, mill)
    }

    pub(super) fn make(&mut self, who: usize, item: &str, amount: u32) {
        let c = self.s.content.clone();
        // The plain recipe carries the name of what it makes.
        let recipe = c
            .find_recipe(item)
            .and_then(|id| c.recipes.iter().find(|r| c.find_recipe(&r.id) == Some(id)))
            .unwrap_or_else(|| panic!("nothing makes {item}"));
        // Of the machines that can, the one that comes first in the game.
        let machines = recipe.machines.iter().map(|m| c.machine(*m).unwrap());
        let machine = machines.min_by_key(|m| m.stage.0).unwrap().id.clone();
        while self.s.players[who].has(item) < amount {
            let (at, mill) = self.shop(who, &machine);
            // No more at once than a machine takes in.
            let most = recipe.inputs.iter().map(|(_, n)| (48 / n).max(1)).min().unwrap_or(1);
            let runs = (amount - self.s.players[who].has(item)).div_ceil(recipe.outputs[0].1).min(most);
            self.hold(who, recipe.inputs.iter().map(|(input, n)| (*input, n * runs)));
            self.feed_mill(who, mill);
            self.go(who, self.stands(at), 6000);
            let id = c.find_recipe(&recipe.id).unwrap();
            self.s.act(who, PlayerCommand::SetRecipe { entity: at, recipe: Some(id) });
            for (input, n) in &recipe.inputs {
                let input = c.item(*input).unwrap().id.clone();
                self.put_in(who, at, &input, n * runs);
            }
            let wanted = runs * recipe.outputs[0].1;
            for _ in 0..60 {
                if self.s.players[who].inside(at, item) >= wanted {
                    break;
                }
                self.s.run(400);
                self.feed_mill(who, mill);
                self.go(who, self.stands(at), 6000);
            }
            assert!(self.s.players[who].inside(at, item) >= wanted, "{machine} never makes {wanted} {item}");
            for (out, _) in &recipe.outputs {
                let name = c.item(*out).unwrap().id.clone();
                let there = self.s.players[who].inside(at, &name);
                if there > 0 && c.item(*out).unwrap().stack > 0 {
                    let had = self.s.players[who].has(&name);
                    self.s.act(who, PlayerCommand::Take { entity: at, item: *out, amount: there });
                    self.s.until(20, &name, |s| s.players[who].has(&name) > had);
                }
            }
            println!("{who}: {wanted} {item} from the {machine}, tick {}", self.s.server().game().world.tick());
        }
    }

    fn feed_mill(&mut self, who: usize, mill: EntityId) {
        self.go(who, self.stands(mill), 9000);
        let left = self.s.players[who].inside(mill, "barley");
        if left < 30 {
            self.obtain(who, "barley", 60);
            self.go(who, self.stands(mill), 9000);
            self.put_in(who, mill, "barley", 60);
        }
    }
}
