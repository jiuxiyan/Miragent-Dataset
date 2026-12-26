#![feature(core_intrinsics, funnel_shifts)]

fn main() {
    let operands: (u32, u32, u32) = (1_u32, 2, 32);
    unsafe {
        std::intrinsics::unchecked_funnel_shr(operands.0, operands.1, operands.2);
    }
}
