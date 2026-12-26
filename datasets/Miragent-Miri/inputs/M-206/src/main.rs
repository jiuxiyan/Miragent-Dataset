#![feature(core_intrinsics)]
fn main() {

    unsafe {
        std::intrinsics::unchecked_div(i16::MIN, -1);
    }
}
