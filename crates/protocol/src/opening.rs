//! The first message each way. Its layout is the same in every version, for ever.
//!
//! ```text
//! client:  "FFNW", protocol u16 (low byte first), content hash 32 bytes
//! server:  the same 38 bytes about itself, then a refusal as UTF-8 text up to the end
//!          of the message; no text means: go on
//! ```

const MAGIC: [u8; 4] = *b"FFNW";

/// Who we are: compared before anything else is said.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Opening {
    pub protocol: u16,
    pub content: [u8; 32],
}

/// The bytes are not the first message of any version of this game.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct NotOurs;

impl std::fmt::Display for NotOurs {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("the other side does not speak this game's language")
    }
}

impl std::error::Error for NotOurs {}

impl Opening {
    pub const BYTES: usize = 38;

    /// This program's opening, with the hash of its content.
    pub fn ours(content: [u8; 32]) -> Self {
        Self { protocol: crate::PROTOCOL, content }
    }

    pub fn encode(&self) -> Vec<u8> {
        let mut out = MAGIC.to_vec();
        out.extend_from_slice(&self.protocol.to_le_bytes());
        out.extend_from_slice(&self.content);
        out
    }

    pub fn decode(bytes: &[u8]) -> Result<Self, NotOurs> {
        if bytes.len() != Self::BYTES || bytes[..4] != MAGIC {
            return Err(NotOurs);
        }
        let mut content = [0; 32];
        content.copy_from_slice(&bytes[6..]);
        Ok(Self { protocol: u16::from_le_bytes([bytes[4], bytes[5]]), content })
    }

    /// The server's answer to a client. With a refusal the connection ends after it.
    pub fn answer(&self, client: &Self) -> Reply {
        let refusal = if client.protocol < self.protocol {
            Some(format!(
                "Your game is too old for this server (it speaks version {}, the server {}). Please update your game.",
                client.protocol, self.protocol
            ))
        } else if client.protocol > self.protocol {
            Some(format!(
                "This server is too old for your game (it speaks version {}, your game {}). The server needs an update.",
                self.protocol, client.protocol
            ))
        } else if client.content != self.content {
            Some("Your game and this server have different game data. Both need the same version of the game.".into())
        } else {
            None
        };
        Reply { server: *self, refusal }
    }
}

/// The server's first message.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Reply {
    pub server: Opening,
    /// Why the client can't play here, for a person to read.
    pub refusal: Option<String>,
}

impl Reply {
    /// No refusal is longer, in bytes.
    pub const LONGEST_TEXT: usize = 1000;

    /// A refusal for another reason than the version, such as a full server.
    pub fn refuse(server: Opening, why: &str) -> Self {
        let mut end = why.len().min(Self::LONGEST_TEXT);
        while !why.is_char_boundary(end) {
            end -= 1;
        }
        // An empty text would mean "go on".
        let why = if end == 0 { "The server refused the connection." } else { &why[..end] };
        Self { server, refusal: Some(why.into()) }
    }

    pub fn encode(&self) -> Vec<u8> {
        let mut out = self.server.encode();
        if let Some(why) = &self.refusal {
            if let Some(checked) = Self::refuse(self.server, why).refusal {
                out.extend_from_slice(checked.as_bytes());
            }
        }
        out
    }

    pub fn decode(bytes: &[u8]) -> Result<Self, NotOurs> {
        if bytes.len() < Opening::BYTES || bytes.len() > Opening::BYTES + Self::LONGEST_TEXT {
            return Err(NotOurs);
        }
        let (first, text) = bytes.split_at(Opening::BYTES);
        let text = std::str::from_utf8(text).map_err(|_| NotOurs)?;
        Ok(Self { server: Opening::decode(first)?, refusal: (!text.is_empty()).then(|| text.into()) })
    }
}
