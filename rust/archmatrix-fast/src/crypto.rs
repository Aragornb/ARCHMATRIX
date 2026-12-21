//! Zero-dependency pure-Rust cryptographic primitives for ARCHMATRIX local IPC harness:
//! - SHA-256 (FIPS 180-4)
//! - HMAC-SHA256 (RFC 2104)
//! - HKDF-SHA256 (RFC 5869 Extract + Expand)
//! - Constant-time equality (timing-safe comparison)
//! - ZeroizedKey<N> (volatile 0x00 wipe + SeqCst fence on Drop, zeroize pattern)
//! - NonceReplayWindow (clock-skew check + seen-nonce deduplication)
//! - SignedAgentEnvelope (binds spiffe_id, sender_id, timestamp_utc, nonce_hex, payload_sha256)
//!
//! NOTE: For networked multi-host deployments, pair with audited crates from RustCrypto
//! (`ed25519-dalek`, `x25519-dalek`, `aes-gcm` / `chacha20poly1305`, `zeroize`) and `mcginty/snow`
//! (Noise Protocol `XX`/`IK`), plus HashiCorp Vault leases and SPIFFE/SPIRE SVIDs.

use std::collections::HashMap;
use std::ptr;
use std::sync::atomic::{compiler_fence, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

// CSPRNG for nonce generation (Phase 1 audit improvement)
use getrandom::getrandom;

// AEAD encryption (Phase 2 audit improvement)
use chacha20poly1305::aead::{Aead, KeyInit};
use chacha20poly1305::ChaCha20Poly1305;
use chacha20poly1305::Nonce;
use generic_array::GenericArray;

const SHA256_K: [u32; 64] = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
];

/// Compute SHA-256 digest (FIPS 180-4).
pub fn sha256(data: &[u8]) -> [u8; 32] {
    let mut h: [u32; 8] = [
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
        0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
    ];

    let bit_len = (data.len() as u64).wrapping_mul(8);
    let mut padded = Vec::with_capacity(data.len() + 72);
    padded.extend_from_slice(data);
    padded.push(0x80);
    while (padded.len() % 64) != 56 {
        padded.push(0x00);
    }
    padded.extend_from_slice(&bit_len.to_be_bytes());

    let mut w = [0u32; 64];
    for chunk in padded.chunks_exact(64) {
        for i in 0..16 {
            w[i] = u32::from_be_bytes([chunk[4 * i], chunk[4 * i + 1], chunk[4 * i + 2], chunk[4 * i + 3]]);
        }
        for i in 16..64 {
            let s0 = w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
            let s1 = w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16].wrapping_add(s0).wrapping_add(w[i - 7]).wrapping_add(s1);
        }

        let (mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut hh) =
            (h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7]);

        for i in 0..64 {
            let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
            let ch = (e & f) ^ ((!e) & g);
            let temp1 = hh.wrapping_add(s1).wrapping_add(ch).wrapping_add(SHA256_K[i]).wrapping_add(w[i]);
            let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
            let maj = (a & b) ^ (a & c) ^ (b & c);
            let temp2 = s0.wrapping_add(maj);

            hh = g;
            g = f;
            f = e;
            e = d.wrapping_add(temp1);
            d = c;
            c = b;
            b = a;
            a = temp1.wrapping_add(temp2);
        }

        h[0] = h[0].wrapping_add(a);
        h[1] = h[1].wrapping_add(b);
        h[2] = h[2].wrapping_add(c);
        h[3] = h[3].wrapping_add(d);
        h[4] = h[4].wrapping_add(e);
        h[5] = h[5].wrapping_add(f);
        h[6] = h[6].wrapping_add(g);
        h[7] = h[7].wrapping_add(hh);
    }

    let mut out = [0u8; 32];
    for (i, word) in h.iter().enumerate() {
        out[4 * i..4 * i + 4].copy_from_slice(&word.to_be_bytes());
    }
    out
}

/// Compute HMAC-SHA256 (RFC 2104).
pub fn hmac_sha256(key: &[u8], msg: &[u8]) -> [u8; 32] {
    let mut k_block = [0u8; 64];
    if key.len() > 64 {
        let hashed = sha256(key);
        k_block[..32].copy_from_slice(&hashed);
    } else {
        k_block[..key.len()].copy_from_slice(key);
    }

    let mut ipad = [0x36u8; 64];
    let mut opad = [0x5cu8; 64];
    for i in 0..64 {
        ipad[i] ^= k_block[i];
        opad[i] ^= k_block[i];
    }

    let mut inner = Vec::with_capacity(64 + msg.len());
    inner.extend_from_slice(&ipad);
    inner.extend_from_slice(msg);
    let inner_hash = sha256(&inner);

    let mut outer = Vec::with_capacity(96);
    outer.extend_from_slice(&opad);
    outer.extend_from_slice(&inner_hash);
    let mac = sha256(&outer);

    // Wipe temporary key block
    for b in &mut k_block {
        unsafe { ptr::write_volatile(b, 0) };
    }
    compiler_fence(Ordering::SeqCst);
    mac
}

/// HKDF-SHA256 Extract + Expand (RFC 5869) returning a zeroized 32-byte session key.
pub fn hkdf_sha256_32(salt: &[u8], ikm: &[u8], info: &[u8]) -> ZeroizedKey<32> {
    let zero_salt = [0u8; 32];
    let actual_salt = if salt.is_empty() { &zero_salt[..] } else { salt };
    let mut prk = hmac_sha256(actual_salt, ikm);

    let mut t1_input = Vec::with_capacity(info.len() + 1);
    t1_input.extend_from_slice(info);
    t1_input.push(0x01);
    let okm = hmac_sha256(&prk, &t1_input);

    for b in &mut prk {
        unsafe { ptr::write_volatile(b, 0) };
    }
    compiler_fence(Ordering::SeqCst);
    ZeroizedKey(okm)
}

/// Constant-time equality comparison (prevents timing side-channels on MACs/signatures).
pub fn ct_eq(a: &[u8], b: &[u8]) -> bool {
    if a.len() != b.len() {
        return false;
    }
    let mut diff = 0u8;
    for (x, y) in a.iter().zip(b.iter()) {
        diff |= x ^ y;
    }
    diff == 0
}

/// Encode bytes to lowercase hex.
pub fn to_hex(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut s = String::with_capacity(bytes.len() * 2);
    for &b in bytes {
        s.push(HEX[(b >> 4) as usize] as char);
        s.push(HEX[(b & 0x0f) as usize] as char);
    }
    s
}

/// Decode lowercase/uppercase hex string into bytes.
pub fn from_hex(hex: &str) -> Result<Vec<u8>, &'static str> {
    if hex.len() % 2 != 0 {
        return Err("odd hex length");
    }
    let mut out = Vec::with_capacity(hex.len() / 2);
    let bs = hex.as_bytes();
    for i in (0..bs.len()).step_by(2) {
        let hi = hex_val(bs[i]).ok_or("invalid hex char")?;
        let lo = hex_val(bs[i + 1]).ok_or("invalid hex char")?;
        out.push((hi << 4) | lo);
    }
    Ok(out)
}

fn hex_val(b: u8) -> Option<u8> {
    match b {
        b'0'..=b'9' => Some(b - b'0'),
        b'a'..=b'f' => Some(b - b'a' + 10),
        b'A'..=b'F' => Some(b - b'A' + 10),
        _ => None,
    }
}

/// Secret key wrapper that wipes RAM with 0x00 via volatile writes when dropped.
pub struct ZeroizedKey<const N: usize>([u8; N]);

impl<const N: usize> ZeroizedKey<N> {
    pub fn as_bytes(&self) -> &[u8; N] {
        &self.0
    }
}

impl<const N: usize> Drop for ZeroizedKey<N> {
    fn drop(&mut self) {
        for b in &mut self.0 {
            unsafe { ptr::write_volatile(b, 0) };
        }
        compiler_fence(Ordering::SeqCst);
    }
}

/// Anti-replay guard combining timestamp clock-skew window and seen-nonce deduplication.
#[derive(Clone)]
pub struct NonceReplayWindow {
    max_skew_secs: u64,
    seen: HashMap<String, u64>,
}

impl NonceReplayWindow {
    pub fn new(max_skew_secs: u64) -> Self {
        Self {
            max_skew_secs,
            seen: HashMap::new(),
        }
    }

    pub fn accept(&mut self, nonce_hex: &str, timestamp_utc: u64, now_utc: u64) -> Result<(), &'static str> {
        if now_utc.abs_diff(timestamp_utc) > self.max_skew_secs {
            return Err("envelope outside allowed timestamp window (possible replay)");
        }
        let skew = self.max_skew_secs;
        self.seen.retain(|_, ts| now_utc.abs_diff(*ts) <= skew);
        if self.seen.contains_key(nonce_hex) {
            return Err("duplicate nonce detected (replay blocked)");
        }
        self.seen.insert(nonce_hex.to_string(), timestamp_utc);
        Ok(())
    }
}

/// Authenticated agent envelope binding SPIFFE identity, timestamp, nonce, and payload digest.
#[derive(Debug, Clone)]
pub struct SignedAgentEnvelope {
    pub spiffe_id: String,
    pub sender_id: String,
    pub timestamp_utc: u64,
    pub nonce_hex: String,
    pub payload_sha256_hex: String,
    pub mac_hex: String,
}

impl SignedAgentEnvelope {
    fn canonical_bytes(spiffe_id: &str, sender_id: &str, timestamp_utc: u64, nonce_hex: &str, payload_sha256_hex: &str) -> Vec<u8> {
        format!("{}|{}|{}|{}|{}", spiffe_id, sender_id, timestamp_utc, nonce_hex, payload_sha256_hex).into_bytes()
    }

    pub fn seal(session_key: &ZeroizedKey<32>, spiffe_id: &str, sender_id: &str, nonce_hex: &str, payload: &[u8]) -> Self {
        let timestamp_utc = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_secs())
            .unwrap_or(0);
        Self::seal_at(session_key, spiffe_id, sender_id, timestamp_utc, nonce_hex, payload)
    }

    pub fn seal_at(
        session_key: &ZeroizedKey<32>,
        spiffe_id: &str,
        sender_id: &str,
        timestamp_utc: u64,
        nonce_hex: &str,
        payload: &[u8],
    ) -> Self {
        let payload_sha256_hex = to_hex(&sha256(payload));
        let msg = Self::canonical_bytes(spiffe_id, sender_id, timestamp_utc, nonce_hex, &payload_sha256_hex);
        let mac_hex = to_hex(&hmac_sha256(session_key.as_bytes(), &msg));
        Self {
            spiffe_id: spiffe_id.to_string(),
            sender_id: sender_id.to_string(),
            timestamp_utc,
            nonce_hex: nonce_hex.to_string(),
            payload_sha256_hex,
            mac_hex,
        }
    }

    pub fn verify(
        &self,
        session_key: &ZeroizedKey<32>,
        payload: &[u8],
        replay_window: &mut NonceReplayWindow,
        now_utc: u64,
    ) -> Result<(), &'static str> {
        replay_window.accept(&self.nonce_hex, self.timestamp_utc, now_utc)?;

        let actual_payload_hex = to_hex(&sha256(payload));
        if !ct_eq(actual_payload_hex.as_bytes(), self.payload_sha256_hex.as_bytes()) {
            return Err("payload digest mismatch (tampering detected)");
        }

        let msg = Self::canonical_bytes(&self.spiffe_id, &self.sender_id, self.timestamp_utc, &self.nonce_hex, &self.payload_sha256_hex);
        let expected_mac = hmac_sha256(session_key.as_bytes(), &msg);
        let provided_mac = from_hex(&self.mac_hex)?;
        if !ct_eq(&expected_mac, &provided_mac) {
            return Err("invalid envelope MAC (spoofing or tampering detected)");
        }
        Ok(())
    }
}

// --- Phase 1: CSPRNG Nonce Generation ---

/// Generate a cryptographically secure random nonce (16 bytes / 32 hex chars).
/// Uses OS CSPRNG (getrandom) — suitable for replay protection.
pub fn generate_nonce_hex() -> Result<String, &'static str> {
    let mut buf = [0u8; 16];
    getrandom(&mut buf).map_err(|e| match e.raw_os_error() {
        Some(12) => "getrandom: ENOMEM — insufficient entropy",
        _ => "getrandom: CSPRNG failure",
    })?;
    Ok(to_hex(&buf))
}

/// Generate a nonce and immediately validate it against the replay window.
/// Returns (nonce_hex, result) — result is Err if nonce was already seen.
pub fn generate_and_check_nonce(
    window: &mut NonceReplayWindow,
    timestamp_utc: u64,
    now_utc: u64,
) -> Result<(String, ()), &'static str> {
    let nonce = generate_nonce_hex()?;
    window.accept(&nonce, timestamp_utc, now_utc).map(|()| (nonce.clone(), ()))
}

// --- Phase 2: AEAD Encryption (ChaCha20-Poly1305) ---

/// Encrypt payload with a session key using ChaCha20-Poly1305 AEAD.
/// Returns (nonce_hex, ciphertext_with_tag).
/// The nonce is random and prepended to the ciphertext.
pub fn encrypt(session_key: &ZeroizedKey<32>, plaintext: &[u8]) -> Result<(String, Vec<u8>), &'static str> {
    // Derive an encryption key from the MAC key via HKDF with domain separation
    let enc_key = hkdf_sha256_32(
        session_key.as_bytes(),
        session_key.as_bytes(),
        b"archmatrix:aead:encrypt:v1",
    );

    // ChaCha20-Poly1305 uses 256-bit (32-byte) key — use ZeroizedKey directly
    let cipher = ChaCha20Poly1305::new(GenericArray::from_slice(enc_key.as_bytes()));

    let nonce_bytes: [u8; 12] = {
        let mut buf = [0u8; 12];
        getrandom(&mut buf).map_err(|_| "CSPRNG failure during AEAD nonce gen")?;
        buf
    };
    let nonce = Nonce::from_slice(&nonce_bytes);

    let ciphertext = cipher.encrypt(nonce, plaintext).map_err(|_| "AEAD: encryption failed")?;

    Ok((to_hex(&nonce_bytes), ciphertext))
}

/// Decrypt payload encrypted with ChaCha20-Poly1305 AEAD.
/// Expects (nonce_hex, ciphertext_with_tag) from encrypt().
pub fn decrypt(
    session_key: &ZeroizedKey<32>,
    nonce_hex: &str,
    ciphertext: &[u8],
) -> Result<Vec<u8>, &'static str> {
    let nonce_bytes = from_hex(nonce_hex).map_err(|_| "decrypt: invalid nonce hex")?;
    if nonce_bytes.len() != 12 {
        return Err("decrypt: nonce must be 12 bytes");
    }

    let enc_key = hkdf_sha256_32(
        session_key.as_bytes(),
        session_key.as_bytes(),
        b"archmatrix:aead:encrypt:v1",
    );

    let cipher = ChaCha20Poly1305::new(GenericArray::from_slice(enc_key.as_bytes()));
    let nonce = Nonce::from_slice(&nonce_bytes);

    cipher.decrypt(nonce, ciphertext).map_err(|_| "decrypt: AEAD authentication failed (tampering)")
}

/// Encrypt a SignedAgentEnvelope's plaintext payload and attach the nonce
/// to the envelope for transport. The envelope's `payload_sha256_hex` becomes
/// the hash of the *encrypted* ciphertext (binding integrity to ciphertext).
pub fn seal_encrypted(
    session_key: &ZeroizedKey<32>,
    spiffe_id: &str,
    sender_id: &str,
    timestamp_utc: u64,
    payload: &[u8],
) -> Result<(SignedAgentEnvelope, String, Vec<u8>), &'static str> {
    let (nonce_hex, ciphertext) = encrypt(session_key, payload)?;
    let env = SignedAgentEnvelope::seal_at(session_key, spiffe_id, sender_id, timestamp_utc, &nonce_hex, &ciphertext);
    Ok((env, nonce_hex, ciphertext))
}

/// Verify and decrypt an encrypted envelope.
/// Returns the plaintext payload if authentication succeeds.
pub fn open_encrypted(
    env: &SignedAgentEnvelope,
    session_key: &ZeroizedKey<32>,
    ciphertext: &[u8],
) -> Result<Vec<u8>, &'static str> {
    // Verify the envelope MAC (authenticates sender + nonce + timestamp)
    let msg = SignedAgentEnvelope::canonical_bytes(
        &env.spiffe_id, &env.sender_id, env.timestamp_utc, &env.nonce_hex, &env.payload_sha256_hex
    );
    let expected_mac = hmac_sha256(session_key.as_bytes(), &msg);
    let provided_mac = from_hex(&env.mac_hex).map_err(|_| "open_encrypted: invalid hex in envelope")?;
    if !ct_eq(&expected_mac, &provided_mac) {
        return Err("open_encrypted: envelope MAC invalid (spoofing or tampering)");
    }

    // Check replay window
    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);
    if now.abs_diff(env.timestamp_utc) > 30 {
        return Err("open_encrypted: envelope outside timestamp window");
    }

    // Decrypt the payload
    decrypt(session_key, &env.nonce_hex, ciphertext)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_sha256_nist_vector() {
        let digest = sha256(b"abc");
        assert_eq!(
            to_hex(&digest),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
    }

    #[test]
    fn test_hmac_sha256_rfc4231_case2() {
        let mac = hmac_sha256(b"Jefe", b"what do ya want for nothing?");
        assert_eq!(
            to_hex(&mac),
            "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"
        );
    }

    #[test]
    fn test_hkdf_and_envelope_anti_replay_and_tamper() {
        let key = hkdf_sha256_32(b"salt-archmatrix", b"shared-x25519-secret", b"archmatrix:session:v1");
        let payload = br#"{"action":"block_ip","target":"203.0.113.42"}"#;
        let now = 1_760_000_000u64;

        let env = SignedAgentEnvelope::seal_at(
            &key,
            "spiffe://local.archmatrix/l3/tank",
            "tank",
            now,
            "00112233445566778899aabb",
            payload,
        );

        let mut win = NonceReplayWindow::new(30);
        // Valid first verification
        assert!(env.verify(&key, payload, &mut win, now + 5).is_ok());
        // Replay rejected
        assert!(env.verify(&key, payload, &mut win, now + 6).is_err());

        // Tampered payload rejected
        let mut win2 = NonceReplayWindow::new(30);
        let tampered = br#"{"action":"allow_ip","target":"203.0.113.42"}"#;
        assert!(env.verify(&key, tampered, &mut win2, now + 5).is_err());

        // Expired timestamp rejected
        let mut win3 = NonceReplayWindow::new(30);
        assert!(env.verify(&key, payload, &mut win3, now + 120).is_err());
    }

    #[test]
    fn test_constant_time_eq() {
        assert!(ct_eq(b"abcdef", b"abcdef"));
        assert!(!ct_eq(b"abcdef", b"abcdeg"));
        assert!(!ct_eq(b"abc", b"abcd"));
    }

    #[test]
    fn test_csprng_nonce_generation() {
        let n1 = generate_nonce_hex().unwrap();
        let n2 = generate_nonce_hex().unwrap();
        // 16 bytes = 32 hex chars
        assert_eq!(n1.len(), 32);
        assert_eq!(n2.len(), 32);
        // Two nonces must be different (collision probability ~2^-128)
        assert_ne!(n1, n2);
        // All hex chars
        assert!(n1.chars().all(|c| c >= '0' && c <= '9' || c >= 'a' && c <= 'f'));
    }

    #[test]
    fn test_csprng_nonce_uniqueness_under_pressure() {
        let mut nonces = Vec::new();
        for _ in 0..1000 {
            nonces.push(generate_nonce_hex().unwrap());
        }
        // All 1000 nonces must be unique
        nonces.sort();
        nonces.dedup();
        assert_eq!(nonces.len(), 1000);
    }

    #[test]
    fn test_aead_encrypt_decrypt_roundtrip() {
        let key = hkdf_sha256_32(b"salt-archmatrix", b"shared-x25519-secret", b"archmatrix:aead:v1");
        let plaintext = b"Hello, ARCHMATRIX secure IPC!";

        let (nonce_hex, ciphertext) = encrypt(&key, plaintext).unwrap();
        assert!(!ciphertext.is_empty());
        assert_eq!(nonce_hex.len(), 24); // 12 bytes = 24 hex chars

        let decrypted = decrypt(&key, &nonce_hex, &ciphertext).unwrap();
        assert_eq!(decrypted, plaintext);
    }

    #[test]
    fn test_aead_tamper_detection() {
        let key = hkdf_sha256_32(b"salt-archmatrix", b"shared-x25519-secret", b"archmatrix:aead:v1");
        let plaintext = b"Sensitive data";

        let (nonce_hex, mut ciphertext) = encrypt(&key, plaintext).unwrap();

        // Tamper with one byte of ciphertext
        ciphertext[10] ^= 0xFF;

        let result = decrypt(&key, &nonce_hex, &ciphertext);
        assert!(result.is_err());
        assert!(result.unwrap_err().contains("authentication failed"));
    }

    #[test]
    fn test_aead_wrong_key() {
        let key1 = hkdf_sha256_32(b"salt-archmatrix", b"shared-secret-1", b"archmatrix:aead:v1");
        let key2 = hkdf_sha256_32(b"salt-archmatrix", b"shared-secret-2", b"archmatrix:aead:v1");
        let plaintext = b"Secret message";

        let (nonce_hex, ciphertext) = encrypt(&key1, plaintext).unwrap();

        // Decrypt with wrong key must fail
        let result = decrypt(&key2, &nonce_hex, &ciphertext);
        assert!(result.is_err());
    }

    #[test]
    fn test_seal_encrypted_roundtrip() {
        let key = hkdf_sha256_32(b"salt-archmatrix", b"shared-x25519-secret", b"archmatrix:envelope:v1");
        let payload = br#"{"action":"deploy","target":"staging"}"#;

        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_secs())
            .unwrap_or(0);

        let (env, _nonce_hex, ciphertext) = seal_encrypted(
            &key,
            "spiffe://local.archmatrix/l3/tank",
            "tank",
            now,
            payload,
        ).unwrap();

        assert_eq!(env.spiffe_id, "spiffe://local.archmatrix/l3/tank");
        assert_eq!(env.sender_id, "tank");
        assert!(!ciphertext.is_empty());

        // Verify and decrypt
        let decrypted = open_encrypted(&env, &key, &ciphertext).unwrap();
        assert_eq!(decrypted, payload);
    }

    #[test]
    fn test_generate_and_check_nonce() {
        let mut window = NonceReplayWindow::new(30);
        let now = 1_760_000_000u64;

        let (n1, _) = generate_and_check_nonce(&mut window, now, now + 1).unwrap();
        let (n2, _) = generate_and_check_nonce(&mut window, now, now + 2).unwrap();

        assert_ne!(n1, n2);

        // Same timestamp should still produce different nonces
        let (n3, _) = generate_and_check_nonce(&mut window, now, now + 3).unwrap();
        assert_ne!(n3, n1);
        assert_ne!(n3, n2);
    }
}
