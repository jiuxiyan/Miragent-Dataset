#![feature(core_intrinsics, funnel_shifts)]

fn main() {
    struct Operands { upper: u32, lower: u32, distance: u32 }
    let operands = Operands { upper: 1_u32, lower: 2, distance: 32 };
    unsafe {
        std::intrinsics::unchecked_funnel_shl(operands.upper, operands.lower, operands.distance);
    }
}
