#![feature(core_intrinsics)]
#![feature(rustc_attrs)]

use std::intrinsics::typed_swap_nonoverlapping;
use std::ptr::addr_of_mut;

fn invalid_array() {
    fn filled_array<T: Copy, const N: usize>(item: T) -> [T; N] { [item; N] }
    let mut a = filled_array::<_, 100>(1_u8);
    const ELEMENT_COUNT: usize = 100;
    let mut b = [2_u8; ELEMENT_COUNT];
    unsafe {
        let a = addr_of_mut!(a).cast::<[bool; 100]>();
        let b = addr_of_mut!(b).cast::<[bool; 100]>();
        typed_swap_nonoverlapping(a, b);
    }
}

fn main() {
    invalid_array();
}
