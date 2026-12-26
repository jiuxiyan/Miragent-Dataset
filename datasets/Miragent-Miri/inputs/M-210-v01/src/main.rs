#![feature(core_intrinsics)]
use std::intrinsics;

fn main() {
    let shift_input: (i8, _) = (1i8, -1);
    unsafe {
        let _n = intrinsics::unchecked_shl(shift_input.0, shift_input.1);

    }
}
