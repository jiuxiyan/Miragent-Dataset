#![feature(core_intrinsics)]
fn main() {

    unsafe { std::intrinsics::exact_div(i64::MIN, -1) };
}
