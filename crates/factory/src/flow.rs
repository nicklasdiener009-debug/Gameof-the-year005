//! How much the pipes of a main can carry. Sharing out says who gives and who takes how much in
//! a second, and this cuts it down to what fits through.
//!
//! The pipes are read as a tree: from the first spot outwards, pipes side by side adding up.
//! A pipe that closes a ring carries nothing extra. On a tree there is one way between two
//! spots, so matching what is given with what is taken as near as can be, and passing on only
//! what fits, moves the most that can be moved. What is near is served first; what shares a
//! pipe shares it by how much it could do.

use crate::pipes::split;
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
        let mut next: Vec<Vec<(usize, u64)>> = vec![vec![]; spots];
        for ((a, b), rate) in wide {
            next[a].push((b, rate));
            next[b].push((a, rate));
        }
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

    /// Cuts down what each spot gives and takes, so that no pipe carries more than it can.
    /// What is given is as much as what is taken, before and after.
    pub(crate) fn fit(&self, give: &mut [u64], take: &mut [u64]) {
        // Most mains never come near what their pipes can carry.
        if give.iter().sum::<u64>() <= self.narrowest {
            return;
        }
        let n = give.len();
        // What a spot and all behind it can give and lack.
        let (mut has, mut lacks) = (give.to_vec(), take.to_vec());
        // What of that its pipes pass towards the root.
        let (mut up_has, mut up_lacks) = (vec![0; n], vec![0; n]);
        for hop in self.order.iter().rev() {
            for behind in &self.order[hop.from..hop.to] {
                let s = behind.spot;
                let met = has[s].min(lacks[s]);
                (up_has[s], up_lacks[s]) = ((has[s] - met).min(behind.rate), (lacks[s] - met).min(behind.rate));
                has[hop.spot] += up_has[s];
                lacks[hop.spot] += up_lacks[s];
            }
        }
        // Back outwards: of what each could give and take, how much is wanted.
        let (mut gives, mut takes) = (vec![0; n], vec![0; n]);
        for hop in &self.order {
            let v = hop.spot;
            let met = has[v].min(lacks[v]);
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
}

#[cfg(test)]
mod tests {
    use super::Tree;
    use ff_base::Rng;

    #[test]
    fn a_thin_pipe_in_the_middle_holds_everything_back_fairly() {
        // Two givers, a pipe of 50 between two crosses, two takers.
        let tree = Tree::new(6, &[(0, 2, 100), (1, 2, 100), (2, 3, 50), (3, 4, 100), (3, 5, 100)]);
        let (mut give, mut take) = ([60, 60, 0, 0, 0, 0], [0, 0, 0, 0, 90, 30]);
        tree.fit(&mut give, &mut take);
        assert_eq!((give, take), ([25, 25, 0, 0, 0, 0], [0, 0, 0, 0, 38, 12]));
        // A second pipe beside it doubles what goes through.
        let tree = Tree::new(6, &[(0, 2, 100), (1, 2, 100), (2, 3, 50), (3, 2, 50), (3, 4, 100), (3, 5, 100)]);
        let (mut give, mut take) = ([60, 60, 0, 0, 0, 0], [0, 0, 0, 0, 90, 30]);
        tree.fit(&mut give, &mut take);
        assert_eq!((give.iter().sum::<u64>(), take.iter().sum::<u64>()), (100, 100));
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
            Tree::new(n, &pipes).fit(&mut give, &mut take);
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
