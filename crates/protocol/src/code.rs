use ff_base::{Bad, Reader, Wire};

/// Lets somebody into a team that has members. Made by the server when a team is founded,
/// and read out from one player to the other.
#[derive(Clone, PartialEq, Eq, Default)]
pub struct JoinCode(String);

impl JoinCode {
    /// Without letters that look or sound like another one.
    const LETTERS: &'static [u8; 20] = b"ABCDEFGHJKMNPRSTWXYZ";
    const LONG: usize = 8;
    pub(crate) const LONGEST: usize = 64;

    /// One of 25 thousand million codes.
    pub fn from_random(mut random: u64) -> Self {
        let mut next = || {
            let letter = Self::LETTERS[(random % 20) as usize];
            random /= 20;
            char::from(letter)
        };
        Self((0..Self::LONG).map(|_| next()).collect())
    }

    /// What a person typed: small letters, spaces and dashes are fine.
    pub fn typed(text: &str) -> Self {
        let letters = text.chars().filter(|c| c.is_ascii_alphanumeric()).take(Self::LONGEST);
        Self(letters.map(|c| c.to_ascii_uppercase()).collect())
    }

    /// Short, and nothing in it but letters and digits: it is shown, and copied into invitations.
    pub(crate) fn fits(&self) -> bool {
        self.0.len() <= Self::LONGEST && self.0.bytes().all(|b| b.is_ascii_alphanumeric())
    }

    /// Nothing was typed.
    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }

    /// For the members only.
    pub fn text(&self) -> &str {
        &self.0
    }
}

/// Never shown in a log.
impl std::fmt::Debug for JoinCode {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("JoinCode(hidden)")
    }
}

impl Wire for JoinCode {
    fn put(&self, out: &mut Vec<u8>) {
        self.0.put(out);
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        Ok(Self(String::get(r)?))
    }
}
