#![forbid(unsafe_code)]
// Safe-only trigger for the surrealkv internal-key OOB read (RUSTSEC-2026-0452 class).
// `InternalKeyRef::from_encoded` is a safe constructor whose only length guard is a
// `debug_assert!` (compiled out in release). On 1.0.0 the accessor `seq_num()` computes
// `encoded.len() - 8`; for a 3-byte slice this underflows `usize` in release, and the internal
// `read_u64_be` does an unsafe `buffer.as_ptr().add(offset)` 8-byte load far outside the
// allocation -> out-of-bounds UB. On 1.1.0+ the subtraction is `saturating_sub` and the read is
// bounds-checked (returns 0), so the same call exits cleanly. The harness itself has no `unsafe`.
use std::hint::black_box;

use surrealkv::InternalKeyRef;

fn main() {
    // Short malformed key: only 3 bytes, smaller than the 8-byte trailer.
    let encoded: Vec<u8> = black_box(vec![0x01u8, 0x02, 0x03]);
    let r = InternalKeyRef::from_encoded(black_box(&encoded[..]));
    let seq = r.seq_num(); // 1.0.0 release: underflow -> raw-pointer OOB read; 1.1.0: 0
    black_box(seq);
    let trailer = r.trailer();
    black_box(trailer);
    println!("survived: seq={seq} trailer={trailer} (clean only on the fixed arm)");
}
