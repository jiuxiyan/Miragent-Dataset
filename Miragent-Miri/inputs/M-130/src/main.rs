#![feature(core_intrinsics)]

fn main() {
    let mut data = [0u8; 16];
    unsafe {
        let a = data.as_mut_ptr();
        let b = a.wrapping_offset(1) as *mut _;

        std::intrinsics::copy_nonoverlapping(a, b, 2);
    }
}
