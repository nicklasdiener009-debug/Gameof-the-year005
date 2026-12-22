use ff_api::Refusal;
use ff_base::{Bad, Reader, Wire};
use ff_content::{Amounts, Content, Form, ItemId};
use std::collections::BTreeMap;

/// Saddlebags, or the bed of a cart: a chest that moves along. Goods of one kind share
/// stacks, so only the amounts matter and not the places.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Luggage {
    slots: u16,
    items: BTreeMap<ItemId, u32>,
}

impl Luggage {
    pub fn new(slots: u16) -> Self {
        Self { slots, items: BTreeMap::new() }
    }

    pub fn slots(&self) -> u16 {
        self.slots
    }
    pub fn items(&self) -> impl Iterator<Item = (ItemId, u32)> + '_ {
        self.items.iter().map(|(i, n)| (*i, *n))
    }
    pub fn count(&self, item: ItemId) -> u32 {
        self.items.get(&item).copied().unwrap_or(0)
    }

    /// Slots in use.
    pub fn used(&self, content: &Content) -> u64 {
        let stacks = |(i, n): (&ItemId, &u32)| u64::from(n.div_ceil(content.item(*i).map_or(1, |i| i.stack).max(1)));
        self.items.iter().map(stacks).sum()
    }

    /// Puts in all or nothing. An item may be named more than once.
    pub fn put(&mut self, content: &Content, items: &Amounts) -> Result<(), Refusal> {
        let mut new = self.clone();
        for &(item, amount) in items {
            let known = content.item(item).ok_or(Refusal::NoSuchThing {})?;
            if known.form != Form::Solid || known.stack == 0 {
                return Err(Refusal::NotPossibleHere {});
            }
            if amount > 0 {
                let sum = new.items.entry(item).or_default();
                *sum = sum.checked_add(amount).ok_or(Refusal::NoRoom {})?;
            }
        }
        if new.used(content) > u64::from(new.slots) {
            return Err(Refusal::NoRoom {});
        }
        *self = new;
        Ok(())
    }

    /// Takes out all or nothing.
    pub fn take(&mut self, items: &Amounts) -> Result<(), Refusal> {
        let mut new = self.clone();
        for (item, amount) in items {
            let left = new.count(*item).checked_sub(*amount).ok_or(Refusal::NotEnoughItems {})?;
            if left == 0 {
                new.items.remove(item);
            } else {
                new.items.insert(*item, left);
            }
        }
        *self = new;
        Ok(())
    }

    pub(crate) fn write(&self, out: &mut Vec<u8>) {
        self.items.put(out);
    }

    /// More than fits today stays: the content may have changed since.
    pub(crate) fn read(content: &Content, slots: u16, r: &mut Reader) -> Result<Self, Bad> {
        let items = <BTreeMap<ItemId, u32> as Wire>::get(r)?;
        let good = |(i, n): (&ItemId, &u32)| *n > 0 && content.item(*i).is_some_and(|i| i.form == Form::Solid);
        items.iter().all(good).then_some(Self { slots, items }).ok_or(Bad::Value)
    }
}
