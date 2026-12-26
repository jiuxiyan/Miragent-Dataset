#![feature(core_intrinsics)]

fn main() {
    let _byte_cardinality = u16::from(u8::MAX) + 1;

    unsafe {
        use std::intrinsics::*;

        cttz_nonzero(0u8);
    }
}
