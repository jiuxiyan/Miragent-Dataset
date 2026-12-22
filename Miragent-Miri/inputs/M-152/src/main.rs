#![feature(core_intrinsics)]
fn main() {

    unsafe { std::intrinsics::exact_div(2u16, 3) };
}
