
#![feature(core_intrinsics)]
#![feature(rustc_attrs)]

use std::intrinsics::typed_swap_nonoverlapping;
use std::ptr::addr_of_mut;

fn invalid_scalar() {

    let mut a = match cfg!(left) { true => { 2_u8 }, false => { 1_u8 }, };
    let mut b = match cfg!(right) { true => { 3_u8 }, false => { 1_u8 }, };
    unsafe {
        let a = addr_of_mut!(a).cast::<bool>();
        let b = addr_of_mut!(b).cast::<bool>();
        typed_swap_nonoverlapping(a, b);
    }
}

fn main() {
    invalid_scalar();
}
