//! The lists of one picture, laid out as `include/ff_draw.h` says, so that they can be handed to C.

use crate::moving::Moved;
use crate::scene::{Good, Row, Scene};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(C)]
pub struct BatchHead {
    pub kind: u32,
    pub model: u32,
    pub east: i32,
    pub north: i32,
    pub moved: u32,
    pub first: u32,
    pub count: u32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(C)]
pub struct Pile {
    pub item: u32,
    pub first: u32,
    pub count: u32,
}

#[derive(Clone, Debug, Default)]
pub struct Table {
    pub clock: f32,
    pub batches: Vec<BatchHead>,
    pub rows: Vec<Row>,
    pub piles: Vec<Pile>,
    pub goods: Vec<Good>,
    /// Horses and carts, from [`Scene::moving`].
    pub moved: Vec<Moved>,
}

impl Table {
    /// Everything for a picture at `now`. Batches that changed are in it once.
    pub fn fill(&mut self, scene: &mut Scene, now: f64) {
        self.batches.clear();
        self.rows.clear();
        self.piles.clear();
        self.goods.clear();
        for (&item, goods) in scene.frame(now) {
            self.piles.push(Pile { item, first: self.goods.len() as u32, count: goods.len() as u32 });
            self.goods.extend_from_slice(goods);
        }
        for b in scene.changes() {
            self.batches.push(BatchHead {
                kind: b.key.kind as u32,
                model: b.key.model,
                east: b.key.east,
                north: b.key.north,
                moved: b.moved.into(),
                first: self.rows.len() as u32,
                count: b.rows.len() as u32,
            });
            self.rows.extend(b.rows);
        }
        self.moved.clear();
        self.moved.extend_from_slice(scene.moved());
        self.clock = scene.clock();
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The number of 4-byte fields in the C struct of this name.
    fn fields(name: &str) -> usize {
        let header = include_str!("../include/ff_draw.h");
        let body = header.split(&format!("typedef struct {name} {{")).nth(1).and_then(|b| b.split('}').next());
        let lines = body.expect(name).lines().map(|l| l.split("/*").next().unwrap_or(""));
        lines
            .flat_map(|l| l.split(','))
            .map(|f| match f.split_once('[') {
                Some((_, n)) => n.split(']').next().and_then(|n| n.parse().ok()).unwrap_or(0),
                None => usize::from(f.chars().any(char::is_alphabetic)),
            })
            .sum()
    }

    #[test]
    fn the_header_has_the_same_fields() {
        assert_eq!(fields("FfRow") * 4, size_of::<Row>());
        assert_eq!(fields("FfBatch") * 4, size_of::<BatchHead>());
        assert_eq!(fields("FfGood") * 4, size_of::<Good>());
        assert_eq!(fields("FfPile") * 4, size_of::<Pile>());
        assert_eq!(fields("FfMoved") * 4, size_of::<Moved>());
    }
}
