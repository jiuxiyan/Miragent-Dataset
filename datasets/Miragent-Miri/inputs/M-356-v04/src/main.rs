


#![feature(core_intrinsics)]

use std::mem::{self, MaybeUninit};

fn main() {



    let mut x: MaybeUninit<Box<[u8]>> = MaybeUninit::zeroed();
    let z = std::intrinsics::add_with_overflow(0usize, 0usize);
    unsafe { x.as_mut_ptr().cast::<(usize, bool)>().write(z) };


    let z: *const u8 = &x as *const _ as *const _;
    let first_undef = mem::size_of::<usize>() as isize + 1;
    let mut indices = 0..first_undef;
    while let Some(i) = indices.next() {
        let byte = unsafe { *z.offset(i) };
        assert_eq!(byte, 0);
    }
    let v = unsafe { *z.offset(first_undef) };

    if v == 0 {
        println!("it is zero");
    }
}
