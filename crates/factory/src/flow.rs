//! How much the pipes of a main can carry. Sharing out says who gives and who takes how much in
//! a second, and this cuts it down to what fits through.
//!
//! The pipes are read as a tree: from the first spot outwards, pipes side by side adding up.
//! A pipe that closes a ring carries nothing extra, and the widest pipes make the tree. On a tree there is one way between two
//! spots, so matching what is given with what is taken as near as can be, and passing on only
//! what fits, moves the most that can be moved. What is near is served first; what shares a
//! pipe shares it by how much it could do.

use crate::sharing::split;
use std::collections::BTreeMap;

/// The pipes of a main, as a tree over its spots.
#[derive(Clone, Default, Debug)]
pub(crate) struct Tree {
    /// Spots from the root outwards, so that the spots behind one follow each other.
    order: Vec<Hop>,
    /// What the narrowest pipes carry.
    narrowest: u64,
}

#[derive(Clone, Copy, Debug)]
struct Hop {
    spot: usize,
    /// What the pipes towards the root carry in a second.
    rate: u64,
    /// The hops behind this one, in `order`.
    from: usize,
    to: usize,
}

impl Tree {
    /// `pipes` joins two of `spots` spots and says what one carries in a second.
    pub(crate) fn new(spots: usize, pipes: &[(usize, usize, u64)]) -> Self {
        let mut wide: BTreeMap<(usize, usize), u64> = BTreeMap::new();
        for (a, b, rate) in pipes.iter().filter(|p| p.0 != p.1) {
            let sum = wide.entry((*a.min(b), *a.max(b))).or_default();
            *sum = sum.saturating_add(*rate);
        }
        // The widest first, so that a thin pipe across never takes the place of a wide one.
        let mut wide: Vec<((usize, usize), u64)> = wide.into_iter().collect();
        wide.sort_by_key(|(ends, rate)| (u64::MAX - rate, *ends));
        let mut groups: Vec<usize> = (0..spots).collect();
        fn group(groups: &mut [usize], mut s: usize) -> usize {
            while groups[s] != s {
                groups[s] = groups[groups[s]];
                s = groups[s];
            }
            s
        }
        let mut next: Vec<Vec<(usize, u64)>> = vec![vec![]; spots];
        for ((a, b), rate) in wide {
            let (x, y) = (group(&mut groups, a), group(&mut groups, b));
            if x != y {
                groups[x] = y;
                next[a].push((b, rate));
                next[b].push((a, rate));
            }
        }
        next.iter_mut().for_each(|n| n.sort_unstable());
        let mut seen = vec![false; spots];
        let mut order: Vec<Hop> = Vec::with_capacity(spots);
        let mut narrowest = u64::MAX;
        // From where the most pipes meet, so that what hangs there side by side is equal.
        let mut roots: Vec<usize> = (0..spots).collect();
        roots.sort_by_key(|s| usize::MAX - next[*s].len());
        for root in roots {
            if std::mem::replace(&mut seen[root], true) {
                continue;
            }
            let mut at = order.len();
            order.push(Hop { spot: root, rate: 0, from: 0, to: 0 });
            while at < order.len() {
                order[at].from = order.len();
                for (spot, rate) in &next[order[at].spot] {
                    if !std::mem::replace(&mut seen[*spot], true) {
                        order.push(Hop { spot: *spot, rate: *rate, from: 0, to: 0 });
                        narrowest = narrowest.min(*rate);
                    }
                }
                order[at].to = order.len();
                at += 1;
            }
        }
        Self { order, narrowest }
    }

    /// Whether giving and taking so much, as much of the one as of the other, fits.
    pub(crate) fn holds(&self, give: &[u64], take: &[u64]) -> bool {
        // Most mains never come near what their pipes can carry.
        if give.iter().sum::<u64>() <= self.narrowest {
            return true;
        }
        // What goes from each spot towards the root.
        let mut over: Vec<i64> = give.iter().zip(take).map(|(g, t)| *g as i64 - *t as i64).collect();
        self.order.iter().rev().all(|hop| {
            self.order[hop.from..hop.to].iter().all(|b| {
                let sum = over[b.spot];
                over[hop.spot] += sum;
                sum.unsigned_abs() <= b.rate
            })
        })
    }

    /// Moves as much from those who give to those who take as still fits, and cuts `give`
    /// and `take` down to that. `net` is what went towards the root from each spot already
    /// in this second, and is brought up to date.
    pub(crate) fn pass(&self, give: &mut [u64], take: &mut [u64], net: &mut [i64]) {
        let n = give.len();
        // What a spot and all behind it can give and lack.
        let (mut has, mut lacks) = (give.to_vec(), take.to_vec());
        // What of that its pipes pass towards the root.
        let (mut up_has, mut up_lacks) = (vec![0; n], vec![0; n]);
        for hop in self.order.iter().rev() {
            for behind in &self.order[hop.from..hop.to] {
                let s = behind.spot;
                let met = has[s].min(lacks[s]);
                let free = |used: i64| (behind.rate as i64 - used).max(0) as u64;
                up_has[s] = (has[s] - met).min(free(net[s]));
                up_lacks[s] = (lacks[s] - met).min(free(-net[s]));
                has[hop.spot] += up_has[s];
                lacks[hop.spot] += up_lacks[s];
            }
        }
        // Back outwards: of what each could give and take, how much is wanted.
        let (mut gives, mut takes) = (vec![0; n], vec![0; n]);
        for hop in &self.order {
            let v = hop.spot;
            let met = has[v].min(lacks[v]);
            net[v] += gives[v] as i64 - takes[v] as i64;
            let behind = &self.order[hop.from..hop.to];
            // Shared between the spot itself and those behind it by what each can do.
            let share = |asked: u64, own: u64, up: &[u64]| {
                let weights: Vec<u64> = std::iter::once(own).chain(behind.iter().map(|b| up[b.spot])).collect();
                split(asked, &weights)
            };
            let given = share(met + gives[v], give[v], &up_has);
            let taken = share(met + takes[v], take[v], &up_lacks);
            (give[v], take[v]) = (given[0], taken[0]);
            for (i, b) in behind.iter().enumerate() {
                (gives[b.spot], takes[b.spot]) = (given[i + 1], taken[i + 1]);
            }
        }
    }

    /// The sharing of one second when the pipes can't take all of it: the same order as
    /// without them, one kind after the other through what is still free. So what a thin
    /// pipe holds back is made up from whoever can still get there. `most` is how full
    /// by-products let the spring fill the tanks. Returns what each gets, what each gives
    /// of by-products and from the ground, and how full each tank is afterwards.
    pub(crate) fn squeeze(&self, have: &Stocks, most: u64) -> (Vec<u64>, Vec<u64>, Vec<u64>, Vec<u64>) {
        let n = have.want.len();
        let mut net = vec![0; n];
        let mut pass = |from: &mut [u64], to: &mut [u64]| {
            let (mut give, mut take) = (from.to_vec(), to.to_vec());
            self.pass(&mut give, &mut take, &mut net);
            from.iter_mut().zip(&give).for_each(|(a, b)| *a -= b);
            to.iter_mut().zip(&take).for_each(|(a, b)| *a -= b);
            (give, take)
        };
        let over = |a: &[u64], b: &[u64]| -> Vec<u64> { a.iter().zip(b).map(|(a, b)| a.saturating_sub(*b)).collect() };
        let (mut want, mut waste, mut fresh) = (have.want.to_vec(), have.waste.to_vec(), have.fresh.to_vec());
        let mut level = have.level.to_vec();
        let part = split(most, have.room);

        pass(&mut waste, &mut want);
        let gone = pass(&mut over(&level, &part), &mut want).0;
        level = over(&level, &gone);
        pass(&mut fresh, &mut want);
        pass(&mut level, &mut want);
        let came = pass(&mut waste, &mut over(have.room, &level)).1;
        level.iter_mut().zip(came).for_each(|(a, b)| *a += b);
        let came = pass(&mut fresh, &mut over(&part, &level)).1;
        level.iter_mut().zip(came).for_each(|(a, b)| *a += b);
        // Tanks come to stand equally high, as far as the pipes let them.
        let even = split(level.iter().sum(), have.room);
        let (gone, came) = pass(&mut over(&level, &even), &mut over(&even, &level));
        level.iter_mut().zip(gone.iter().zip(&came)).for_each(|(a, (g, c))| *a = *a - g + c);

        (over(have.want, &want), over(have.waste, &waste), over(have.fresh, &fresh), level)
    }
}

/// What everybody on a main has or lacks, by their places.
pub(crate) struct Stocks<'a> {
    pub want: &'a [u64],
    pub waste: &'a [u64],
    pub fresh: &'a [u64],
    pub level: &'a [u64],
    pub room: &'a [u64],
}

#[cfg(test)]
mod tests {
    use super::{Stocks, Tree};
    use ff_base::Rng;

    #[test]
    fn a_thin_pipe_in_the_middle_holds_everything_back_fairly() {
        // Two givers, a pipe of 50 between two crosses, two takers.
        let tree = Tree::new(6, &[(0, 2, 100), (1, 2, 100), (2, 3, 50), (3, 4, 100), (3, 5, 100)]);
        let (mut give, mut take) = ([60, 60, 0, 0, 0, 0], [0, 0, 0, 0, 90, 30]);
        tree.pass(&mut give, &mut take, &mut [0; 6]);
        assert_eq!((give, take), ([25, 25, 0, 0, 0, 0], [0, 0, 0, 0, 38, 12]));
        // A second pipe beside it doubles what goes through.
        let tree = Tree::new(6, &[(0, 2, 100), (1, 2, 100), (2, 3, 50), (3, 2, 50), (3, 4, 100), (3, 5, 100)]);
        let (mut give, mut take) = ([60, 60, 0, 0, 0, 0], [0, 0, 0, 0, 90, 30]);
        tree.pass(&mut give, &mut take, &mut [0; 6]);
        assert_eq!((give.iter().sum::<u64>(), take.iter().sum::<u64>()), (100, 100));
        // A thin pipe across a wide way takes nothing from it.
        let tree = Tree::new(3, &[(0, 1, 100), (1, 2, 100), (0, 2, 50)]);
        assert!(tree.holds(&[100, 0, 0], &[0, 0, 100]));
    }

    #[test]
    fn what_a_thin_pipe_holds_back_comes_from_elsewhere() {
        // A full spring behind a thin pipe, and a tank right beside the one who wants.
        let tree = Tree::new(3, &[(0, 2, 50), (1, 2, 100)]);
        let have = Stocks {
            want: &[0, 0, 80],
            waste: &[0, 0, 0],
            fresh: &[200, 0, 0],
            level: &[0, 500, 0],
            room: &[0, 500, 0],
        };
        assert_eq!(tree.squeeze(&have, 500), (vec![0, 0, 80], vec![0, 0, 0], vec![50, 0, 0], vec![0, 470, 0]));
    }

    /// Any tree: nothing appears, nothing goes beyond what was asked or what a pipe carries,
    /// and nothing that could still move stays.
    #[test]
    fn as_much_as_fits_goes_through_any_tree() {
        let mut rng = Rng::new(7, "flow");
        for round in 0..3000 {
            let n = 2 + rng.below(9) as usize;
            let pipes: Vec<(usize, usize, u64)> =
                (1..n).map(|v| (rng.below(v as u64) as usize, v, 1 + rng.below(40))).collect();
            let (mut give, mut take) = (vec![0u64; n], vec![0u64; n]);
            for _ in 0..rng.below(200) {
                let (a, b) = (rng.below(n as u64) as usize, rng.below(n as u64) as usize);
                give[a] += 1;
                take[b] += 1;
            }
            let (asked_give, asked_take) = (give.clone(), take.clone());
            Tree::new(n, &pipes).pass(&mut give, &mut take, &mut vec![0; n]);
            assert_eq!(give.iter().sum::<u64>(), take.iter().sum::<u64>(), "{round}");
            assert!((0..n).all(|v| give[v] <= asked_give[v] && take[v] <= asked_take[v]), "{round}");
            // What goes over the pipe below `v`, outwards counted negative.
            let mut over = vec![0i64; n];
            for v in (1..n).rev() {
                over[v] += give[v] as i64 - take[v] as i64;
                let (parent, sum) = (pipes[v - 1].0, over[v]);
                over[parent] += sum;
                assert!(sum.unsigned_abs() <= pipes[v - 1].2, "{round}");
            }
            // From a spot with something left there is no free way to one that lacks.
            for start in (0..n).filter(|v| give[*v] < asked_give[*v]).collect::<Vec<_>>() {
                let (mut seen, mut todo) = (vec![false; n], vec![start]);
                seen[start] = true;
                while let Some(v) = todo.pop() {
                    assert_eq!(take[v], asked_take[v], "{round}");
                    for (i, (a, b, rate)) in pipes.iter().enumerate() {
                        let up = i + 1;
                        let next = match v {
                            _ if v == *b && over[up] < *rate as i64 => *a,
                            _ if v == *a && -over[up] < *rate as i64 => *b,
                            _ => continue,
                        };
                        if !std::mem::replace(&mut seen[next], true) {
                            todo.push(next);
                        }
                    }
                }
            }
        }
    }
}
