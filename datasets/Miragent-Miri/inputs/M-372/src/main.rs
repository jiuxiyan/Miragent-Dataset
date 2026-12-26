


#![allow(integer_to_ptr_transmutes)]

use std::mem;

fn main() {
    let _x: &i32 = unsafe { mem::transmute(16usize) };
}
