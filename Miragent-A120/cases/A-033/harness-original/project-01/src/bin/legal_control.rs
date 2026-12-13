//! In-bounds control: get_uncheck at a valid index must be clean on both versions.
#![forbid(unsafe_code)]

use fast_able::vec::SyncVec;

fn main() {
    let sv = SyncVec::from(vec![10u64, 20, 30]);
    // Index 0 is always in bounds: neither version may report UB here.
    let _ = sv.get_uncheck(0);
}
