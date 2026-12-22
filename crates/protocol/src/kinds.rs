use ff_base::Wire;

/// How a message travels.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Channel {
    /// Arrives once and in order, or the connection ends.
    Reliable,
    /// Arrives soon or never, perhaps twice, in any order.
    Lossy,
}

/// The largest message on the lossy channel: it must fit into one packet everywhere.
pub const LARGEST_LOSSY: usize = 1100;

/// What is fixed for one kind of message.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Kind {
    pub tag: u8,
    pub name: &'static str,
    pub channel: Channel,
    /// Bytes, tag included.
    pub largest: usize,
}

/// The message we wanted to send breaks a limit of its kind. A mistake in our program.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Unfit(pub &'static str);

impl std::fmt::Display for Unfit {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "the message {} is larger than its limits allow", self.0)
    }
}

impl std::error::Error for Unfit {}

/// Defines the messages of one side: number, name and fields as in `wire_enum!`, then
/// the channel and the largest size. The type needs a method `fits(&self) -> bool`.
macro_rules! messages {
    ($(#[$m:meta])* pub enum $name:ident {
        $($(#[$vm:meta])* $tag:literal $v:ident { $($f:ident: $t:ty),* $(,)? } $channel:ident $largest:expr;)*
    }) => {
        ff_base::wire_enum! {
            $(#[$m])* pub enum $name { $($(#[$vm])* $tag $v { $($f: $t),* }),* }
        }
        impl $name {
            pub const KINDS: &'static [$crate::Kind] = &[$($crate::Kind {
                tag: $tag, name: stringify!($v), channel: $crate::Channel::$channel, largest: $largest,
            }),*];

            /// The largest reliable message of this side, for the limits of the transport.
            pub const LARGEST: usize = {
                let (mut most, mut i) = (0, 0);
                while i < Self::KINDS.len() {
                    if Self::KINDS[i].largest > most { most = Self::KINDS[i].largest; }
                    i += 1;
                }
                most
            };

            pub fn kind(&self) -> $crate::Kind {
                match self { $(Self::$v { .. } => $crate::Kind {
                    tag: $tag, name: stringify!($v), channel: $crate::Channel::$channel, largest: $largest,
                }),* }
            }

            /// The bytes, and the channel they must go through.
            pub fn encode(&self) -> Result<($crate::Channel, Vec<u8>), $crate::Unfit> {
                let kind = self.kind();
                let bytes = ff_base::Wire::to_bytes(self);
                if bytes.len() > kind.largest || !self.fits() {
                    return Err($crate::Unfit(kind.name));
                }
                Ok((kind.channel, bytes))
            }

            /// Refuses everything that `encode` on the other side can't have made. The size
            /// is checked first, so a forged message never costs more than its kind may.
            pub fn decode(channel: $crate::Channel, bytes: &[u8]) -> Result<Self, ff_base::Bad> {
                let tag = *bytes.first().ok_or(ff_base::Bad::Short)?;
                let kind = Self::KINDS.iter().find(|k| k.tag == tag && k.channel == channel);
                if bytes.len() > kind.ok_or(ff_base::Bad::Value)?.largest {
                    return Err(ff_base::Bad::Long);
                }
                let message: Self = ff_base::Wire::from_bytes(bytes)?;
                if message.fits() { Ok(message) } else { Err(ff_base::Bad::Value) }
            }
        }
    };
}
pub(crate) use messages;

/// Cuts a list into pieces of at most `most` entries and `bytes` bytes. A single entry
/// that is larger stands alone, and `encode` refuses it.
pub(crate) fn split<T: Wire>(list: Vec<T>, most: usize, bytes: usize) -> Vec<Vec<T>> {
    let mut pieces: Vec<Vec<T>> = Vec::new();
    let (mut used, mut one) = (0, Vec::new());
    for entry in list {
        one.clear();
        entry.put(&mut one);
        used += one.len();
        match pieces.last_mut() {
            Some(piece) if piece.len() < most && used <= bytes => piece.push(entry),
            _ => {
                used = one.len();
                pieces.push(vec![entry]);
            }
        }
    }
    pieces
}

/// Room for the fields beside a list.
pub(crate) const HEAD: usize = 40;

pub(crate) fn rising<T: PartialOrd>(mut numbers: impl Iterator<Item = T>) -> bool {
    let Some(mut last) = numbers.next() else { return true };
    numbers.all(|n| {
        let up = n > last;
        last = n;
        up
    })
}
