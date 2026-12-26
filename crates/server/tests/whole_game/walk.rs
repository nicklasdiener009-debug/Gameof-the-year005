use super::*;

impl Run {
    fn move_for(&mut self, turn: u16, forward: i8, jump: bool, n: u64) {
        let command = Cmd::Move { right: Axis::new(0), forward: Axis::new(forward), turn, jump, sprint: true };
        self.game.carry_out(&Entry::Move { player: self.player, command }).unwrap();
        self.step(n);
    }

    // When the straight path hits a cliff or a tree, preview short runs using
    // the same collision and jumping rules as a player. Replay the way out.
    fn detour(&mut self, to: Pos) -> bool {
        let distance = |p: Pos| p.distance(Pos::new(to.x, p.y, to.z));
        let start = distance(self.feet());
        let mut queue = std::collections::BinaryHeap::new();
        let mut seen = BTreeSet::new();
        let mut paths = vec![(self.feet(), self.game.world.players().motion(self.player).unwrap(), vec![])];
        queue.push((std::cmp::Reverse(start), 0usize));
        while let Some((_, k)) = queue.pop() {
            let (at, motion, path) = paths[k].clone();
            if distance(at) + 3000 < start || distance(at) < 1500 {
                for turn in path {
                    self.move_for(turn, 127, true, 30);
                }
                return true;
            }
            if paths.len() > 10000 {
                break;
            }
            for i in 0..8 {
                let turn = i * 8192;
                let input = ff_players::Input { forward: 127, turn, jump: true, sprint: true, right: 0, crouch: false };
                let (mut p, mut m) = (at, motion);
                for _ in 0..30 {
                    ff_players::walk(
                        &mut p,
                        &mut m,
                        &input,
                        100,
                        &*self.map,
                        &(&*self.map, self.game.world.building()),
                    );
                }
                if !seen.insert((p.x / 2000, p.z / 2000)) {
                    continue;
                }
                let mut next = path.clone();
                next.push(turn);
                queue.push((std::cmp::Reverse(distance(p) + next.len() as u64 * 1800), paths.len()));
                paths.push((p, m, next));
            }
        }
        false
    }

    pub(super) fn walk(&mut self, to: Pos, near: i32) {
        assert!(self.try_walk(to, near), "stuck {:?} -> {to:?}", self.feet());
    }
    pub(super) fn try_walk(&mut self, to: Pos, near: i32) -> bool {
        let mut best = u64::MAX;
        for i in 0..20000 {
            let at = self.feet();
            let (x, z) = (f64::from(to.x - at.x), f64::from(to.z - at.z));
            if x.hypot(z) < f64::from(near) {
                self.move_for(0, 0, false, 6);
                return true;
            }
            if i % 5 == 0 {
                let distance = at.distance(Pos::new(to.x, at.y, to.z));
                if distance + 200 >= best {
                    if !self.detour(to) {
                        return false;
                    }
                    best = u64::MAX;
                    continue;
                }
                best = distance;
            }
            let turn = (x.atan2(z) / std::f64::consts::TAU * 65536.0).round() as i32 as u16;
            self.move_for(turn, 127, false, 6);
        }
        false
    }
}
