use ff_base::{Bad, Reader, Wire};
use rustls::client::danger::{HandshakeSignatureValid, ServerCertVerified, ServerCertVerifier};
use rustls::crypto::{ring, CryptoProvider};
use rustls::pki_types::{CertificateDer, PrivateKeyDer, PrivatePkcs8KeyDer, ServerName, UnixTime};
use rustls::{CertificateError, DigitallySignedStruct, Error, SignatureScheme, SupportedCipherSuite};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;

/// Names the protocol inside the encryption. Never changes: versions are compared in the
/// first message, where a refusal can be read.
const ALPN: &[u8] = b"ffnw";

/// SHA-256 of a server's certificate, written as 64 hexadecimal digits.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Fingerprint(pub [u8; 32]);

impl std::fmt::Display for Fingerprint {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        self.0.iter().try_for_each(|b| write!(f, "{b:02x}"))
    }
}

impl std::fmt::Debug for Fingerprint {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{self}")
    }
}

impl std::str::FromStr for Fingerprint {
    type Err = BadIdentity;

    fn from_str(text: &str) -> Result<Self, BadIdentity> {
        let digits: Option<Vec<u8>> = text.chars().map(|c| c.to_digit(16).map(|d| d as u8)).collect();
        let digits = digits.filter(|d| d.len() == 64).ok_or(BadIdentity)?;
        let mut bytes = [0; 32];
        for (byte, two) in bytes.iter_mut().zip(digits.chunks(2)) {
            *byte = two[0] << 4 | two[1];
        }
        Ok(Self(bytes))
    }
}

/// Not a fingerprint, or not a stored identity.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct BadIdentity;

impl std::fmt::Display for BadIdentity {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("not a valid fingerprint or server identity")
    }
}

impl std::error::Error for BadIdentity {}

/// A server's certificate and secret key. Keep it, or players need a new fingerprint
/// after each start.
#[derive(Clone)]
pub struct Identity {
    certificate: Vec<u8>,
    key: Vec<u8>,
}

impl std::fmt::Debug for Identity {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "Identity({}, key hidden)", self.fingerprint())
    }
}

impl Identity {
    pub fn new() -> std::io::Result<Self> {
        let made = rcgen::generate_simple_self_signed(Vec::new()).map_err(std::io::Error::other)?;
        Ok(Self { certificate: made.cert.der().to_vec(), key: made.signing_key.serialize_der() })
    }

    pub fn fingerprint(&self) -> Fingerprint {
        Fingerprint(sha256(&self.certificate))
    }

    /// For a file that only the server may read: it holds the secret key.
    pub fn to_secret_bytes(&self) -> Vec<u8> {
        let mut out = Vec::new();
        for part in [&self.certificate, &self.key] {
            (part.len() as u64).put(&mut out);
            out.extend_from_slice(part);
        }
        out
    }

    pub fn from_secret_bytes(bytes: &[u8]) -> Result<Self, BadIdentity> {
        let mut r = Reader::new(bytes);
        let mut part = || -> Result<Vec<u8>, Bad> {
            let n = r.length()?;
            Ok(r.bytes(n)?.to_vec())
        };
        let read = part().and_then(|certificate| Ok(Self { certificate, key: part()? }));
        let identity = read.map_err(|_| BadIdentity)?;
        r.end().map_err(|_| BadIdentity)?;
        // Certificate and key must be usable and belong together.
        identity.server_config().map_err(|_| BadIdentity)?;
        Ok(identity)
    }

    pub(crate) fn server_config(&self) -> std::io::Result<quinn::ServerConfig> {
        let key = PrivateKeyDer::Pkcs8(PrivatePkcs8KeyDer::from(self.key.clone()));
        let mut tls = rustls::ServerConfig::builder_with_provider(provider())
            .with_protocol_versions(&[&rustls::version::TLS13])
            .map_err(std::io::Error::other)?
            .with_no_client_auth()
            .with_single_cert(vec![CertificateDer::from(self.certificate.clone())], key)
            .map_err(std::io::Error::other)?;
        tls.alpn_protocols = vec![ALPN.to_vec()];
        // Every connection checks the certificate anew.
        tls.send_tls13_tickets = 0;
        let quic = quinn::crypto::rustls::QuicServerConfig::try_from(tls).map_err(std::io::Error::other)?;
        Ok(quinn::ServerConfig::with_crypto(Arc::new(quic)))
    }
}

/// Also gives a flag that is set when the server turned out to be another one.
pub(crate) fn client_config(expected: Fingerprint) -> std::io::Result<(quinn::ClientConfig, Arc<AtomicBool>)> {
    let wrong = Arc::new(AtomicBool::new(false));
    let verifier = OnlyThisOne { expected, wrong: wrong.clone(), provider: provider() };
    let mut tls = rustls::ClientConfig::builder_with_provider(provider())
        .with_protocol_versions(&[&rustls::version::TLS13])
        .map_err(std::io::Error::other)?
        .dangerous()
        .with_custom_certificate_verifier(Arc::new(verifier))
        .with_no_client_auth();
    tls.alpn_protocols = vec![ALPN.to_vec()];
    tls.resumption = rustls::client::Resumption::disabled();
    let quic = quinn::crypto::rustls::QuicClientConfig::try_from(tls).map_err(std::io::Error::other)?;
    Ok((quinn::ClientConfig::new(Arc::new(quic)), wrong))
}

/// Deprecated only because it has no keys that resist quantum computers. The library that
/// has them, aws-lc, needs cmake and is not allowed here.
#[allow(deprecated)]
fn provider() -> Arc<CryptoProvider> {
    Arc::new(ring::default_provider())
}

/// From 0 up to 1, different on every computer.
pub(crate) fn random() -> f64 {
    let mut bytes = [0; 4];
    // Without chance the middle is good enough.
    provider().secure_random.fill(&mut bytes).map_or(0.5, |()| f64::from(u32::from_le_bytes(bytes)) / 2f64.powi(32))
}

fn sha256(bytes: &[u8]) -> [u8; 32] {
    let SupportedCipherSuite::Tls13(suite) = ring::cipher_suite::TLS13_AES_128_GCM_SHA256;
    let mut hash = [0; 32];
    hash.copy_from_slice(suite.common.hash_provider.hash(bytes).as_ref());
    hash
}

/// Accepts exactly one certificate, whoever signed it. The signature check below proves
/// that the server also has the key to it: the certificate alone is public.
#[derive(Debug)]
struct OnlyThisOne {
    expected: Fingerprint,
    wrong: Arc<AtomicBool>,
    provider: Arc<CryptoProvider>,
}

impl ServerCertVerifier for OnlyThisOne {
    fn verify_server_cert(
        &self,
        certificate: &CertificateDer<'_>,
        _: &[CertificateDer<'_>],
        _: &ServerName<'_>,
        _: &[u8],
        _: UnixTime,
    ) -> Result<ServerCertVerified, Error> {
        if sha256(certificate) == self.expected.0 {
            return Ok(ServerCertVerified::assertion());
        }
        self.wrong.store(true, Ordering::Relaxed);
        Err(CertificateError::ApplicationVerificationFailure.into())
    }

    fn verify_tls12_signature(
        &self,
        _: &[u8],
        _: &CertificateDer<'_>,
        _: &DigitallySignedStruct,
    ) -> Result<HandshakeSignatureValid, Error> {
        Err(Error::General("only TLS 1.3 is used".into()))
    }

    fn verify_tls13_signature(
        &self,
        message: &[u8],
        certificate: &CertificateDer<'_>,
        signature: &DigitallySignedStruct,
    ) -> Result<HandshakeSignatureValid, Error> {
        let known = &self.provider.signature_verification_algorithms;
        let checked = rustls::crypto::verify_tls13_signature(message, certificate, signature, known);
        if checked.is_err() {
            self.wrong.store(true, Ordering::Relaxed);
        }
        checked
    }

    fn supported_verify_schemes(&self) -> Vec<SignatureScheme> {
        self.provider.signature_verification_algorithms.supported_schemes()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_hash_is_sha256() {
        let known = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
        assert_eq!(Fingerprint(sha256(b"abc")).to_string(), known);
        assert_eq!(known.parse(), Ok(Fingerprint(sha256(b"abc"))));
        for bad in ["", "ba", &known[1..], &known.replace('b', "x"), &format!("{known}0")] {
            assert_eq!(bad.parse::<Fingerprint>(), Err(BadIdentity));
        }
    }

    #[test]
    fn an_identity_can_be_kept() {
        let (one, other) = (Identity::new().unwrap(), Identity::new().unwrap());
        assert_ne!(one.fingerprint(), other.fingerprint());
        let bytes = one.to_secret_bytes();
        assert_eq!(Identity::from_secret_bytes(&bytes).unwrap().fingerprint(), one.fingerprint());
        for end in 0..bytes.len() {
            assert!(Identity::from_secret_bytes(&bytes[..end]).is_err());
        }
        // The key of one with the certificate of the other.
        let mixed = Identity { certificate: one.certificate, key: other.key };
        assert!(Identity::from_secret_bytes(&mixed.to_secret_bytes()).is_err());
        assert!(!format!("{mixed:?}").contains("key: ["));
    }
}
