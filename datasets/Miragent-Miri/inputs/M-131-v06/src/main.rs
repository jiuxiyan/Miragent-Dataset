#![feature(core_intrinsics)]

fn main() {
    let mut data;
    data = [0u16; 8];
    let ptr = (&mut data[0] as *mut u16 as *mut u8).wrapping_add(1) as *mut u16;

    unsafe {

        std::intrinsics::copy_nonoverlapping(&data[5], ptr, 0);
    }
}
