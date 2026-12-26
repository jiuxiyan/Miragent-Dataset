


#![allow(integer_to_ptr_transmutes)]

use std::mem;

fn main() {
    let _alignment_requirements = (core::mem::align_of::<i32>(), core::mem::align_of::<&i32>());

    let _x: &i32 = unsafe { mem::transmute(16usize) };
}
