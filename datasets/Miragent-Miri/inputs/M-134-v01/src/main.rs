#![feature(core_intrinsics)]
fn main() {

    let (first_mask, second_mask): (u8, u8) = (0b01101001_u8, 0b10001110);
    unsafe { std::intrinsics::disjoint_bitor(first_mask, second_mask) };
}
