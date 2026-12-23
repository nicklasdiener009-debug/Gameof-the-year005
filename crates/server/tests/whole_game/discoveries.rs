use super::*;

impl Run {
    // Coverage is the union of real play from the same ending save. Only
    // assertions share the results. Each route starts with its own inventory,
    // permissions and record of which goods it can draw from bulk stock.
    pub(super) fn explore(&mut self) {
        let map = self.map.clone();
        let c = self.c.clone();
        let save = self.game.sections();
        let stock = self.made.clone();
        let mut covered = self.game.world.progress().team(TEAM).unwrap().unlocked().clone();
        // Old workshops and wrecks favour plans. Visit by index in the
        // generated map, and stay for a complete search at each one.
        let sites: Vec<_> = map.old_machines().collect();
        for i in [7, 23, 34, 16, 22, 49, 28, 44, 5, 11, 17, 39, 8, 33, 9, 54, 20, 43] {
            let p = sites[i];
            self.walk(Pos::new(p.x, map.height(p.x, p.z), p.z), 7500);
            self.step((c.balance["blueprint_search_seconds"] as u64 + 1) * ff_base::STEPS_PER_SECOND);
            assert!(self.game.world.hunt(TEAM).unwrap().searched.contains(&(p.x, p.z)));
        }
        covered.extend(self.game.world.progress().team(TEAM).unwrap().unlocked());
        println!("after search {}", covered.len());
        // The same circuit in either direction. A clock offers different
        // drawings depending on those already kept. F/R is direction, a
        // digit picks the drawing in screen order and - walks past.
        let circuit = [
            "pilgrim",
            "wreckers",
            "shepherds",
            "echo",
            "masons",
            "red_vat",
            "bleachers",
            "harvest",
            "flax",
            "quicksilver",
            "wax",
            "pitch",
            "drowned",
            "silkworm",
            "foresters",
            "beacon",
        ];
        for route in [
            "F0110010100021121",
            "R1200122222011202",
            "R2112110201202020",
            "F1211100112021000",
            "F-222212220210112",
            "R-200200000120120",
            "F-21-1202121-000-",
            "R--2222---1--1010",
            "R--121--22----122",
            "F--110--1022-2-10",
            "F-000000-2021--0-",
            "F2-002011--21121-",
            "R----02-2----11-2",
            "F-102011222002002",
        ] {
            self.game = Game::from_sections(c.clone(), map.clone(), save.clone()).unwrap();
            self.made = stock.clone();
            assert_eq!(route.len(), circuit.len() + 1);
            let mut order = circuit;
            let reverse = route.starts_with('R');
            if reverse {
                order.reverse();
            }
            for (name, pick) in order.into_iter().zip(route.bytes().skip(1)) {
                let clock = c.find_clock(&format!("{name}_clock")).unwrap();
                let p = c.clock(clock).unwrap();
                // The direct way back crosses a cliff.
                if reverse && name == "wreckers" {
                    self.walk(Pos::new(0, 0, 1000000), 20000);
                }
                self.walk(Pos::new(p.x, map.height(p.x, p.z), p.z), 16000);
                if pick == b'-' {
                    continue;
                }

                for &(item, amount) in &p.goods {
                    self.stock(self.player, &[(item, amount)]);
                    self.act(Cmd::GiveForClock { clock, bonus: 0, item, amount });
                }
                let drawings = self.game.world.progress().drawings(TEAM, clock);

                let unlock = drawings[usize::from(pick - b'0')];
                self.act(Cmd::KeepDrawing { clock, unlock });
            }
            self.walk(self.yard, 500);
            self.work();
            covered.extend(self.game.world.progress().team(TEAM).unwrap().unlocked());
            println!("after {route} {} {}", covered.len(), self.ran.len());
        }
        let missing: Vec<_> =
            c.unlocks.iter().filter(|u| !covered.contains(&c.find_unlock(&u.id).unwrap())).map(|u| &u.id).collect();
        assert!(missing.is_empty(), "{missing:?}");
        assert_eq!(self.ran.len(), c.recipes.len());
    }
}
