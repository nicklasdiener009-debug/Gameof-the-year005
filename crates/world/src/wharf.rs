//! Team history that survives a change of bell, a new Hall or a reconnect.
use crate::{LoadError, World};
use ff_api::{Stack, TeamId};
use ff_base::wire_struct;
use ff_content::Amounts;
use ff_economy::orders::Seat;
use ff_economy::Port;
use std::collections::BTreeSet;

wire_struct! {
    #[derive(Default)]
    pub struct Book {
        /// Bell of the last posting. A receipt belongs to this order only.
        pub bell: u64,
        pub terms: Option<ff_economy::orders::Terms>,
        pub imported: u32,
        pub paid: u64,
        pub drawing: bool,
        /// One distinction per kind, even when the call comes round again.
        pub honours: BTreeSet<String>,
        /// Number of the call and non-order batches made since its warning.
        pub fresh: Option<(u32, u32)>,
    }
}

impl Book {
    pub(crate) fn reserve(&mut self, number: u32, amount: u32, n: u64) -> u64 {
        let made = self.fresh.filter(|f| f.0 == number).map_or(0, |f| f.1);
        let add = n.min(u64::from(amount.saturating_sub(made)));
        self.fresh = Some((number, made + add as u32));
        add
    }
}

impl World {
    pub fn book(&self, team: TeamId) -> Option<&Book> {
        self.contracts.books.get(&team)
    }

    pub(crate) fn check_books(&mut self) -> Result<(), LoadError> {
        for (team, book) in &mut self.contracts.books {
            if self.progress.team(*team).is_none() || self.market.as_ref().is_some_and(|m| book.bell > m.bell()) {
                return Err("wharf: unknown team or future signature".into());
            }
            book.honours.retain(|id| self.content.calls.iter().any(|k| k.id == *id));
        }
        Ok(())
    }

    /// A content update can retire a listing or its last machine recipe.
    /// Pay submitted goods at the saved value once, outside price discovery.
    pub(crate) fn retire_orders(&mut self) -> Result<(), LoadError> {
        for (&team, seat) in &mut self.contracts.seats {
            let Some(order) = seat.order.as_ref().filter(|o| !o.complete()) else { continue };
            let listed = self.market.as_ref().is_some_and(|m| m.price(order.item).is_some());
            if listed
                && self
                    .content
                    .recipes
                    .iter()
                    .any(|r| !r.machines.is_empty() && r.outputs.iter().any(|o| o.0 == order.item))
            {
                continue;
            }
            let credit = order.delivered.checked_mul(u64::from(order.value)).ok_or("orders: payment overflow")?;
            self.progress.earn(team, credit).map_err(|_| "orders: cannot pay retired order")?;
            seat.order = None;
        }
        Ok(())
    }

    /// Moving a Hall or building on another team's land cannot change the tariff.
    pub fn port(&self, team: TeamId) -> Option<Port> {
        let market = self.market.as_ref()?;
        let pos = self.map.start(team);
        let region = self
            .map
            .site(self.map.site_at(pos.x, pos.z))
            .and_then(|s| usize::from(s.region).checked_sub(1))
            .or_else(|| self.map.land().home_of(pos.x, pos.z));
        match region.and_then(|r| self.map.regions().get(r)) {
            Some(id) => market.port(id),
            // Small maps have starts but no named regions.
            None => market.start_port(team),
        }
    }

    /// Voluntary sales only. An imported lot can also be made locally. A swap
    /// itself never earns coins, pressure or evidence of machine production.
    pub(crate) fn note_imports(&mut self, team: TeamId, items: &Amounts) {
        let Some(order) = self.order(team).filter(|o| o.accepted && !o.complete()) else { return };
        let bell = order.bell;
        let Some(Port { import: (item, need), .. }) = self.port(team) else { return };
        let Some(book) = self.contracts.books.get_mut(&team).filter(|b| b.bell == bell) else { return };
        for &(i, n) in items {
            if i == item {
                book.imported = book.imported.saturating_add(n).min(need);
            }
        }
    }

    pub(crate) fn add_freight(&self, team: TeamId, seat: &Seat, cargo: &mut Vec<Stack>) {
        let Some(order) = &seat.order else { return };
        let mut extra = 0;
        if let Some(port) = self.port(team) {
            let (item, amount) = port.export;
            cargo.push(Stack { item, amount });
            if self.book(team).is_some_and(|b| b.bell == order.bell && b.imported >= port.import.1) {
                extra = self.number("order_import_parts", 0);
            }
        }
        if self
            .market
            .as_ref()
            .and_then(|m| m.commission(order.item))
            .is_some_and(|row| seat.done.get(&row.after).and_then(|b| b.checked_add(1)) == Some(order.bell))
        {
            let honours = self.book(team).map_or(0, |b| b.honours.len() as u64);
            extra += honours * self.number("order_honour_parts", 0);
        }
        if extra > 0 {
            if let Some(item) = self.part(team, seat.wins) {
                cargo.push(Stack { item, amount: extra.min(u32::MAX.into()) as u32 });
            }
        }
    }
}
