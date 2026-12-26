#![feature(core_intrinsics)]

fn main() {
    fn initial_elements() -> [u16; 8] { [0u16; 8] }
    let mut data = initial_elements();
    let ptr = (&mut data[0] as *mut u16 as *mut u8).wrapping_add(1) as *mut u16;

    unsafe {

        std::intrinsics::copy_nonoverlapping(&data[5], ptr, 0);
    }
}
