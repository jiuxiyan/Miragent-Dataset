#![feature(core_intrinsics)]

fn main() {
    const INITIAL_ELEMENTS: [u16; 8] = [0u16; 8];
    let mut data = INITIAL_ELEMENTS;
    let ptr = (&mut data[0] as *mut u16 as *mut u8).wrapping_add(1) as *mut u16;

    unsafe {

        std::intrinsics::copy_nonoverlapping(&data[5], ptr, 0);
    }
}
