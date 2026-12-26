//! What the outline of something that is raised by hand needs to know: how large it is, and what goes into it.

use ff_api::{Box3, BuildKind};
use ff_base::Pos;
use ff_content::{Amounts, Content, ItemId};
use std::collections::BTreeMap;

/// Whether this is set up piece by piece: machines, and what houses are made of.
pub fn is_raised(content: &Content, kind: &BuildKind) -> bool {
    match kind {
        BuildKind::Machine { .. } => true,
        BuildKind::Structure { id } => content.structure(*id).is_some_and(|s| s.raised),
        BuildKind::Junction { .. } | BuildKind::Vehicle { .. } => false,
    }
}

/// The space it will take. `None` for something this content doesn't have.
pub fn outline_space(content: &Content, kind: &BuildKind, pos: Pos, turn: u8) -> Option<Box3> {
    let (size, ..) = crate::block(content, kind).ok()?;
    Some(Box3::standing(pos, size, turn))
}

/// What of its price isn't in it yet, in the order of the price.
pub fn still_missing(content: &Content, kind: &BuildKind, fitted: &BTreeMap<ItemId, u32>) -> Amounts {
    let Ok((_, price, _)) = crate::block(content, kind) else { return Amounts::new() };
    let left = |(item, n): &(ItemId, u32)| (*item, n.saturating_sub(fitted.get(item).copied().unwrap_or(0)));
    price.iter().map(left).filter(|(_, n)| *n > 0).collect()
}
