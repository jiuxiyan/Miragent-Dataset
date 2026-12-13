//! Safe-only minimal-FLAC constructor for the claxon soundness probe.
//! Everything here is safe Rust: an MSB-first bit packer and table-free bitwise
//! CRC-8 (polynomial 0x07) / CRC-16 (polynomial 0x8005), both init 0 with no
//! reflection and no final xor, matching the FLAC specification and claxon's
//! own `crc` module.
#![forbid(unsafe_code)]

use std::io::Cursor;

use claxon::FlacReader;


/// CRC-8 update, polynomial x^8+x^2+x+1 (0x07), MSB-first.
fn crc8(prev: u8, byte: u8) -> u8 {
    let mut crc = prev ^ byte;
    for _ in 0..8 {
        crc = if crc & 0x80 != 0 {
            (crc << 1) ^ 0x07
        } else {
            crc << 1
        };
    }
    crc
}

/// CRC-16 update, polynomial x^16+x^15+x^2+1 (0x8005), MSB-first.
fn crc16(prev: u16, byte: u8) -> u16 {
    let mut crc = prev ^ ((byte as u16) << 8);
    for _ in 0..8 {
        crc = if crc & 0x8000 != 0 {
            (crc << 1) ^ 0x8005
        } else {
            crc << 1
        };
    }
    crc
}

fn crc8_all(data: &[u8]) -> u8 {
    data.iter().fold(0u8, |c, &b| crc8(c, b))
}

fn crc16_all(data: &[u8]) -> u16 {
    data.iter().fold(0u16, |c, &b| crc16(c, b))
}

/// Packs individual bits MSB-first into bytes.
struct BitWriter {
    bytes: Vec<u8>,
    cur: u8,
    bits: u32,
}

impl BitWriter {
    fn new() -> BitWriter {
        BitWriter {
            bytes: Vec::new(),
            cur: 0,
            bits: 0,
        }
    }

    fn write_bit(&mut self, bit: u8) {
        self.cur = (self.cur << 1) | (bit & 1);
        self.bits += 1;
        if self.bits == 8 {
            self.bytes.push(self.cur);
            self.cur = 0;
            self.bits = 0;
        }
    }

    fn write_bits(&mut self, value: u32, n: u32) {
        for i in (0..n).rev() {
            self.write_bit(((value >> i) & 1) as u8);
        }
    }

    /// Emits the partial final byte, padding its low bits with zeroes.
    fn finish(mut self) -> Vec<u8> {
        if self.bits > 0 {
            self.cur <<= 8 - self.bits;
            self.bytes.push(self.cur);
        }
        self.bytes
    }
}

/// Builds the 34-byte STREAMINFO body: 16-sample bounds, 8 kHz, mono, 16 bps,
/// unknown sample count, all-zero MD5 (legal per the FLAC specification).
fn build_streaminfo() -> Vec<u8> {
    let mut si = Vec::with_capacity(34);
    si.extend_from_slice(&16u16.to_be_bytes()); // min block size, must be >= 16
    si.extend_from_slice(&16u16.to_be_bytes()); // max block size
    si.extend_from_slice(&[0u8, 0, 0]); // min frame size: unknown
    si.extend_from_slice(&[0u8, 0, 0]); // max frame size: unknown
    let sample_rate: u64 = 8000; // 20 bits, non-zero and <= 655350
    let channels_minus_one: u64 = 0; // 3 bits -> one channel
    let bps_minus_one: u64 = 15; // 5 bits -> 16 bits per sample
    let total_samples: u64 = 0; // 36 bits, zero means unknown
    let packed: u64 = (sample_rate << 44)
        | (channels_minus_one << 41)
        | (bps_minus_one << 36)
        | (total_samples & 0x0000_000F_FFFF_FFFF);
    si.extend_from_slice(&packed.to_be_bytes()); // 8 packed bytes
    si.extend_from_slice(&[0u8; 16]); // MD5 signature, zeroes are legal
    assert_eq!(si.len(), 34);
    si
}

/// Builds one mono audio frame: Fixed predictor order 0, Rice residual with
/// partition order 1, Rice parameter 0, all-zero residuals. The number of Rice
/// samples per partition is `block_size / 2` (floor); claxon 0.3.1 uses the same
/// floor division and therefore leaves the tail slot unwritten when block_size
/// is odd, while 0.3.2 rejects that case up front.
fn build_frame(block_size: u16) -> Vec<u8> {
    // Frame header bytes covered by the header CRC-8.
    let mut hdr = Vec::new();
    hdr.extend_from_slice(&[0xFFu8, 0xF8]); // 14-bit sync, reserved 0, fixed blocking
    hdr.push(0x70); // block size code 7: 16-bit (blocksize-1) follows; SR from STREAMINFO
    hdr.push(0x08); // one independent channel, 16 bps, reserved bit 0
    hdr.push(0x00); // frame number 0 as a single-byte var-length int
    hdr.extend_from_slice(&(block_size - 1).to_be_bytes());
    hdr.push(crc8_all(&hdr)); // frame header CRC-8

    let mut bw = BitWriter::new();
    bw.write_bit(0); // mandatory zero padding bit
    bw.write_bits(0b001000, 6); // subframe type: Fixed predictor, order 0
    bw.write_bit(0); // no wasted bits per sample
    bw.write_bits(0b00, 2); // residual coding method: Rice
    bw.write_bits(0b0001, 4); // partition order: 1 -> two partitions
    // Fixed(0) has no warm-up samples. Emit both partitions; each carries
    // floor(block_size / 2) zero residuals (unary 0 = one '1' bit, zero-bit
    // remainder because the Rice parameter is 0).
    for _ in 0..2 {
        bw.write_bits(0b0000, 4); // Rice parameter 0
        for _ in 0..(block_size / 2) {
            bw.write_bit(1);
        }
    }
    let sub = bw.finish();
    // Pinned bit-packing expectation: subframe header 0x10, then the 18 residual
    // bits 000001 000011 000011, zero-padded to 32 bits. Identical for block
    // sizes 4 and 5 because both floor-divide to two samples per partition.
    assert_eq!(sub, vec![0x10u8, 0x04, 0x30, 0xC0]);

    let mut frame = hdr;
    frame.extend_from_slice(&sub);
    let footer = crc16_all(&frame); // CRC-16 over header (incl. CRC-8) + subframe
    frame.extend_from_slice(&footer.to_be_bytes());
    frame
}

/// Assembles a complete one-frame FLAC stream in memory.
fn build_flac(block_size: u16) -> Vec<u8> {
    let mut out = Vec::new();
    out.extend_from_slice(b"fLaC");
    let si = build_streaminfo();
    out.push(0x80); // last metadata block, type 0 (STREAMINFO)
    let len = si.len() as u32;
    let len_bytes = len.to_be_bytes();
    out.extend_from_slice(&len_bytes[1..4]); // 24-bit big-endian block length
    out.extend_from_slice(&si);
    out.extend_from_slice(&build_frame(block_size));
    out
}

/// Independent check that the software CRCs match the FLAC reference vectors
/// that claxon's own `crc` unit tests use.
fn self_check_crc() {
    assert_eq!(crc8_all(&[0x1f]), 0x5d);
    assert_eq!(crc8_all(&[0x04, 0x01]), 0x53);
    assert_eq!(crc8_all(b"abc"), 0x5f);
    assert_eq!(crc16_all(&[0x1f]), 0x8041);
    assert_eq!(crc16_all(&[0x04, 0x01]), 0x1806);
    assert_eq!(crc16_all(b"abc"), 0xcadb);
}

/// Decodes the single frame and hands back the public result for the bin to
/// interpret; never touches `unsafe` itself.
pub fn decode_one(block_size: u16) -> claxon::Result<Option<claxon::Block>> {
    let data = build_flac(block_size);
    let mut reader = FlacReader::new(Cursor::new(data))?;
    let mut frames = reader.blocks();
    frames.read_next_or_eof(Vec::new())
}

pub fn run_self_checks() {
    self_check_crc();
}

