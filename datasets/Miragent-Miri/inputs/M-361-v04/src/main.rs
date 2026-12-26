


#![feature(core_intrinsics)]

use std::mem::{self, MaybeUninit};

fn main() {


    let x: MaybeUninit<Box<[u8]>> = unsafe {
        let z = std::intrinsics::add_with_overflow(0usize, 0usize);
        std::mem::transmute::<(usize, bool), MaybeUninit<Box<[u8]>>>(z)
    };


    let z: *const u8 = &x as *const _ as *const _;
    let first_undef = mem::size_of::<usize>() as isize + 1;
    for i in 0..first_undef {
        let byte = unsafe { *z.offset(i) };
        assert_eq!(byte, 0);
    }
    let v = unsafe { *z.offset(first_undef) };

    match v {
        0 => {
        println!("it is zero");
    },
        _ => {},
    }
}
