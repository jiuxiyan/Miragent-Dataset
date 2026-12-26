#![feature(core_intrinsics)]

use std::intrinsics::*;

fn main() {
    let operands: (u32, u32) = (3u32, 0);
    unsafe {
        let _n = unchecked_rem(operands.0, operands.1);
    }
}
