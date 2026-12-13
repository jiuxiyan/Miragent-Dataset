#![forbid(unsafe_code)]
// RUSTSEC-2020-0039 OOB-read probe (byte-identical source on both arms; only simple-slab differs).
// After inserting one element (len 1) the harness reads index 5. The vulnerable 0.3.2 Index::index
// performs no bounds check and dereferences self.mem.offset(5), far outside the malloc'd region
// (Miri UB, rc1). The fixed 0.3.3 adds `assert!(index < self.len)` and panics cleanly (rc101).
use simple_slab::Slab;

fn main() {
    let mut slab: Slab<u32> = Slab::with_capacity(2);
    slab.insert(0xAA_BB_CC_DDu32);
    // index 5 is out of bounds for a one-element slab.
    let stolen = slab[5usize];
    println!("oob_index: unexpectedly read {stolen} at out-of-range index 5");
}
