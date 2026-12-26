#![feature(core_intrinsics)]
fn main() {

    unsafe { std::intrinsics::exact_div(-19i8, 2) };
}
