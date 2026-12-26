#![feature(core_intrinsics)]

fn main() {
    fn filled_array<T: Copy, const N: usize>(item: T) -> [T; N] { [item; N] }
    let mut data = filled_array::<_, 8>(0u16);
    let ptr = (&mut data[0] as *mut u16 as *mut u8).wrapping_add(1) as *mut u16;

    unsafe {

        std::intrinsics::copy_nonoverlapping(&data[5], ptr, 0);
    }
}
