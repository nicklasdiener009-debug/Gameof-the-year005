//! A small solver: the cheapest amounts x >= 0 that satisfy a list of limits.

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Is {
    AtLeast,
    AtMost,
    Exactly,
}

/// Sum of `cells` (column, factor) compared with `limit`.
#[derive(Clone, Debug)]
pub struct Row {
    pub cells: Vec<(usize, f64)>,
    pub is: Is,
    pub limit: f64,
}

const TINY: f64 = 1e-9;
/// Below this a row that must be zero counts as zero.
const CLOSE: f64 = 1e-7;

/// Far more steps than any plan takes. Better no answer than a game that hangs.
const STEPS: usize = 20_000;

/// Most limits are zero, so many corners fall together and the search could walk in circles
/// between them. So it steers by limits that are moved a very little, each by another amount,
/// and carries the true ones along for the answer.
fn nudge(row: usize) -> f64 {
    1e-6 * (1.0 + (row as f64 * 0.618_033_988_75).fract())
}

struct Table {
    /// One line per row. The last two cells are the true limit and the moved one.
    a: Vec<Vec<f64>>,
    base: Vec<usize>,
    width: usize,
}

impl Table {
    fn pivot(&mut self, row: usize, col: usize, cost: &mut [f64]) {
        let by = self.a[row][col];
        for v in &mut self.a[row] {
            *v /= by;
        }
        let chosen = std::mem::take(&mut self.a[row]);
        let clear = |line: &mut [f64]| {
            let times = line[col];
            if times != 0.0 {
                for (v, c) in line.iter_mut().zip(&chosen) {
                    if *c != 0.0 {
                        *v -= times * c;
                    }
                }
                line[col] = 0.0;
            }
        };
        self.a.iter_mut().filter(|line| !line.is_empty()).for_each(|line| clear(line));
        clear(cost);
        self.a[row] = chosen;
        self.base[row] = col;
    }

    /// Walks to the cheapest corner. `false` when there is no lower end.
    fn improve(&mut self, cost: &mut [f64], columns: usize) -> bool {
        for _ in 0..STEPS {
            let falling = (0..columns).filter(|&c| cost[c] < -TINY);
            let Some(col) = falling.min_by(|&x, &y| cost[x].total_cmp(&cost[y])) else { return true };
            let room = |line: &Vec<f64>| line[self.width + 1].max(0.0) / line[col];
            let rows = self.a.iter().enumerate().filter(|(_, line)| line[col] > TINY);
            let Some((row, _)) = rows.min_by(|(_, x), (_, y)| room(x).total_cmp(&room(y))) else { return false };
            self.pivot(row, col, cost);
        }
        false
    }
}

/// `None` when nothing satisfies all rows, or when the cost has no lower end.
pub fn solve(cost: &[f64], rows: &[Row]) -> Option<Vec<f64>> {
    let n = cost.len();
    let slacks = rows.iter().filter(|r| r.is != Is::Exactly).count();
    let real = n + slacks;
    let width = real + rows.len(); // at most one helper column per row
    let mut t = Table { a: Vec::with_capacity(rows.len()), base: Vec::with_capacity(rows.len()), width };
    let (mut slack, mut helper) = (n, real);
    for (at, row) in rows.iter().enumerate() {
        let mut line = vec![0.0; width + 2];
        for &(c, v) in &row.cells {
            line[c] += v;
        }
        line[width] = row.limit;
        let own = (row.is != Is::Exactly).then(|| {
            line[slack] = if row.is == Is::AtMost { 1.0 } else { -1.0 };
            slack += 1;
            slack - 1
        });
        let turn = row.limit < 0.0 || (row.limit == 0.0 && row.is == Is::AtLeast);
        if turn {
            line.iter_mut().for_each(|v| *v = -*v);
        }
        line[width + 1] = line[width] + nudge(at);
        match own.filter(|&s| line[s] > 0.0) {
            Some(s) => t.base.push(s),
            None => {
                line[helper] = 1.0;
                t.base.push(helper);
                helper += 1;
            }
        }
        t.a.push(line);
    }

    // First find any answer: bring the helper columns down to zero.
    let mut first = vec![0.0; width + 2];
    first[real..helper].iter_mut().for_each(|v| *v = 1.0);
    for (line, &b) in t.a.iter().zip(&t.base) {
        if b >= real {
            first.iter_mut().zip(line).for_each(|(f, v)| *f -= v);
        }
    }
    let size = rows.iter().fold(1.0, |m: f64, r| m.max(r.limit.abs()));
    // Where the search only walks on between equal corners, the helpers are down all the
    // same, and that is all that is asked here.
    t.improve(&mut first, helper);
    if -first[width] > CLOSE * size {
        return None;
    }
    // Helpers that are still in use stand at zero; swap them for a real column or drop the row.
    for r in (0..t.a.len()).rev() {
        if t.base[r] >= real {
            match (0..real).find(|&c| t.a[r][c].abs() > CLOSE) {
                Some(c) => t.pivot(r, c, &mut first),
                None => {
                    t.a.swap_remove(r);
                    t.base.swap_remove(r);
                }
            }
        }
    }

    let mut second = vec![0.0; width + 2];
    second[..n].copy_from_slice(cost);
    for (line, &b) in t.a.iter().zip(&t.base) {
        let times = second[b];
        if times != 0.0 {
            second.iter_mut().zip(line).for_each(|(s, v)| *s -= times * v);
        }
    }
    if !t.improve(&mut second, real) {
        return None;
    }
    let mut x = vec![0.0; n];
    for (line, &b) in t.a.iter().zip(&t.base) {
        if b < n {
            x[b] = line[width].max(0.0);
        }
    }
    Some(x)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn row(cells: &[f64], is: Is, limit: f64) -> Row {
        Row { cells: cells.iter().copied().enumerate().collect(), is, limit }
    }

    #[test]
    fn finds_the_cheapest_corner() {
        let rows = [row(&[1.0, 2.0], Is::AtLeast, 4.0), row(&[3.0, 1.0], Is::AtLeast, 6.0)];
        let x = solve(&[1.0, 1.0], &rows).unwrap();
        assert!((x[0] - 1.6).abs() < 1e-9 && (x[1] - 1.2).abs() < 1e-9, "{x:?}");
    }

    #[test]
    fn says_when_it_cannot() {
        assert!(solve(&[1.0], &[row(&[1.0], Is::AtLeast, 2.0), row(&[1.0], Is::AtMost, 1.0)]).is_none());
        assert!(solve(&[-1.0], &[row(&[1.0], Is::AtLeast, 2.0)]).is_none(), "no lower end");
    }

    #[test]
    fn copes_with_a_rule_said_twice() {
        let rows = [row(&[1.0, 1.0], Is::Exactly, 3.0), row(&[2.0, 2.0], Is::Exactly, 6.0)];
        assert_eq!(solve(&[1.0, 2.0], &rows).unwrap(), vec![3.0, 0.0]);
    }
}
