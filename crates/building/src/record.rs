use ff_api::{BuildKind, PortRef, SiteId, TeamId};
use ff_base::{wire_enum, Pos};
use ff_content::TransportId;

wire_enum! {
    /// How something built is written. The ends of a line follow from its ports.
    pub enum Record {
        1 Block { team: TeamId, site: SiteId, kind: BuildKind, pos: Pos, turn: u8 },
        2 Line { team: TeamId, site: SiteId, kind: TransportId, from: PortRef, to: PortRef, via: Vec<Pos> },
    }
}
