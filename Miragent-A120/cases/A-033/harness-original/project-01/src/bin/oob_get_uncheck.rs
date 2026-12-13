//! RUSTSEC-2025-0063 reproduction harness (safe code only).
//!
//! `SyncVec::get_uncheck` is a safe public method. In fast-able < 1.13.7 its
//! body calls `slice::get_unchecked(index)` with no bounds test, so an
//! out-of-bounds index triggers undefined behavior reachable from safe code.
//!
//! 1.13.6: get_unchecked(5) on a len-2 vec -> Miri out-of-bounds UB.
//! 1.13.7: the method was rewritten to index `&u[index]`, so the same call
//!         performs a checked bounds test and panics safely (no UB).
#![forbid(unsafe_code)]

use fast_able::vec::SyncVec;

fn main() {
    let sv = SyncVec::from(vec![10u64, 20]);
    // Index 5 is far beyond the 2-element backing Vec.
    let _ = sv.get_uncheck(5);
}
