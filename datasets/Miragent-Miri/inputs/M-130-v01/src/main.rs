#![feature(core_intrinsics)]

fn main() {
    fn initial_elements() -> [u8; 16] { [0u8; 16] }
    let mut data = initial_elements();
    unsafe {
        let a = data.as_mut_ptr();
        let b = a.wrapping_offset(1) as *mut _;

        std::intrinsics::copy_nonoverlapping(a, b, 2);
    }
}
