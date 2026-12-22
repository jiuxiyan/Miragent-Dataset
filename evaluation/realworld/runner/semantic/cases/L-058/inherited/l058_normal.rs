//! L-058 · functional tests of ChaCha20 that pass on the original release and on the fixed
//! revision alike: the test vector of RFC 8439 (section 2.4.2) with a whole block and a remainder,
//! whole blocks, a message shorter than a block and an empty message. The expected bytes of the
//! remainder vectors were computed with an independent implementation of the algorithm. The nonce
//! and the whole blocks are placed on 4-byte boundaries, where the original reads them as u32.
use crypto2::streamcipher::Chacha20;

const PLAINTEXT: &[u8] = b"Ladies and Gentlemen of the class of '99: If I could offer you only one tip for the future, sunscreen would be it.";
const CIPHERTEXT: &str = "6e2e359a2568f98041ba0728dd0d6981e97e7aec1d4360c20a27afccfd9fae0b\
                          f91b65c5524733ab8f593dabcd62b3571639d624e65152ab8f530c359f0861d8\
                          07ca0dbf500d6a6156a38e088a22b65e52bc514d16ccf806818ce91ab7793736\
                          5af90bbf74a35be6b40b8eedf2785e42874d";

/// The offset at which a slice of `bytes` starts on a 4-byte boundary.
fn aligned_start(bytes: &[u8]) -> usize {
    (4 - bytes.as_ptr() as usize % 4) % 4
}

/// The nonce placed on a 4-byte boundary inside a byte array, at the time the slice is asked for.
struct Nonce([u8; 28]);

impl Nonce {
    fn new(bytes: [u8; 12]) -> Self {
        let mut storage = [0u8; 28];
        storage[16..28].copy_from_slice(&bytes);
        Nonce(storage)
    }

    fn rfc_8439() -> Self {
        let mut bytes = [0u8; 12];
        bytes[7] = 0x4a;
        Self::new(bytes)
    }

    fn filled(value: u8) -> Self {
        Self::new([value; 12])
    }

    fn as_slice(&mut self) -> &[u8] {
        let start = aligned_start(&self.0);
        self.0.copy_within(16..28, start);
        &self.0[start..start + 12]
    }
}

fn unhex(text: &str) -> Vec<u8> {
    let digit = |c: u8| match c {
        b'0'..=b'9' => c - b'0',
        b'a'..=b'f' => c - b'a' + 10,
        _ => panic!("not a hexadecimal digit"),
    };
    text.as_bytes().chunks(2).map(|pair| (digit(pair[0]) << 4) | digit(pair[1])).collect()
}

/// A copy of `message` inside a byte array of 256; the slice it hands out starts on the 4-byte
/// boundary that is computed where the array is at the time, so that it holds wherever the
/// buffer lives.
struct Buffer {
    storage: [u8; 256],
    start: usize,
    len: usize,
}

impl Buffer {
    fn new(message: &[u8]) -> Self {
        let mut buffer = Buffer { storage: [0u8; 256], start: 0, len: message.len() };
        buffer.storage[..message.len()].copy_from_slice(message);
        buffer
    }

    fn as_mut_slice(&mut self) -> &mut [u8] {
        let start = aligned_start(&self.storage);
        if start != self.start {
            self.storage.copy_within(self.start..self.start + self.len, start);
            self.start = start;
        }
        &mut self.storage[self.start..self.start + self.len]
    }

    fn as_slice(&self) -> &[u8] {
        &self.storage[self.start..self.start + self.len]
    }
}

#[test]
fn rfc_8439_test_vector_encrypts_as_specified() {
    let key: [u8; 32] = [
        0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f, 0x10, 0x11,
        0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1a, 0x1b, 0x1c, 0x1d, 0x1e, 0x1f,
    ];
    let mut nonce = Nonce::rfc_8439();
    let mut buffer = Buffer::new(PLAINTEXT);
    Chacha20::new(&key).encrypt_slice(1, nonce.as_slice(), buffer.as_mut_slice());
    assert_eq!(buffer.as_slice(), &unhex(CIPHERTEXT)[..]);
}

#[test]
fn rfc_8439_test_vector_decrypts_back() {
    let key: [u8; 32] = [
        0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f, 0x10, 0x11,
        0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1a, 0x1b, 0x1c, 0x1d, 0x1e, 0x1f,
    ];
    let mut nonce = Nonce::rfc_8439();
    let mut buffer = Buffer::new(&unhex(CIPHERTEXT));
    Chacha20::new(&key).decrypt_slice(1, nonce.as_slice(), buffer.as_mut_slice());
    assert_eq!(buffer.as_slice(), PLAINTEXT);
}

#[test]
fn whole_blocks_in_an_aligned_buffer_round_trip() {
    let mut nonce = Nonce::filled(7);
    let cipher = Chacha20::new(&[0x5au8; 32]);
    let message: Vec<u8> = (0..256u32).map(|i| (i * 3 + 1) as u8).collect();
    let mut buffer = Buffer::new(&message);
    cipher.encrypt_slice(5, nonce.as_slice(), buffer.as_mut_slice());
    assert_ne!(buffer.as_slice(), &message[..]);
    cipher.decrypt_slice(5, nonce.as_slice(), buffer.as_mut_slice());
    assert_eq!(buffer.as_slice(), &message[..]);
}

#[test]
fn sixty_three_bytes_at_block_counter_7() {
    let mut nonce = Nonce::rfc_8439();
    let mut buffer = Buffer::new(&[0xa5u8; 63]);
    Chacha20::new(&[
        0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f, 0x10, 0x11,
        0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1a, 0x1b, 0x1c, 0x1d, 0x1e, 0x1f,
    ])
    .encrypt_slice(7, nonce.as_slice(), buffer.as_mut_slice());
    assert_eq!(
        buffer.as_slice(),
        &unhex("bf3e07711ecbd12bd9852be8cd8487312b9ac8f09d0d4260e872bee5eb50e245127e4001b2acb32dbd0ce8a3bdd72598abaf259762b57863945f30ec7a08e4")[..]
    );
}

#[test]
fn a_message_shorter_than_a_block_round_trips() {
    let cipher = Chacha20::new(&[0x11u8; 32]);
    let mut nonce = Nonce::filled(9);
    for len in [1usize, 7, 31, 63] {
        let message: Vec<u8> = (0..len).map(|i| i as u8).collect();
        let mut buffer = Buffer::new(&message);
        cipher.encrypt_slice(0, nonce.as_slice(), buffer.as_mut_slice());
        assert_ne!(buffer.as_slice(), &message[..]);
        cipher.decrypt_slice(0, nonce.as_slice(), buffer.as_mut_slice());
        assert_eq!(buffer.as_slice(), &message[..]);
    }
}

#[test]
fn an_empty_message_stays_empty() {
    let mut buffer = Buffer::new(&[]);
    let mut nonce = Nonce::filled(1);
    Chacha20::new(&[0u8; 32]).encrypt_slice(3, nonce.as_slice(), buffer.as_mut_slice());
    assert!(buffer.as_slice().is_empty());
}
