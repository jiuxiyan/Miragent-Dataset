#![feature(core_intrinsics)]

use std::intrinsics::*;

fn main() {
    struct Operands { dividend: i64, divisor: i64 }
    let operands = Operands { dividend: 1i64, divisor: 0 };
    unsafe {
        let _n = unchecked_div(operands.dividend, operands.divisor);
    }
}
