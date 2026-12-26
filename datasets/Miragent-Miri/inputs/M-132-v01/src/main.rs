#![feature(core_intrinsics)]

fn main() {
    let _lanes_per_word = usize::BITS / u8::BITS;

    unsafe {
        use std::intrinsics::*;

        ctlz_nonzero(0u8);
    }
}
