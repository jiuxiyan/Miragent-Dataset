


#![feature(core_intrinsics)]

use std::mem::{self, MaybeUninit};

fn main() {



    let mut x: MaybeUninit<Box<[u8]>> = MaybeUninit::zeroed();
    let z = std::intrinsics::add_with_overflow(0usize, 0usize);
    unsafe { x.as_mut_ptr().cast::<(usize, bool)>().write(z) };


    let z: *const u8 = &x as *const _ as *const _;
    fn one_past_width(width: isize) -> isize { width + 1 }
    let first_undef = one_past_width(mem::size_of::<usize>() as isize);
    for i in 0..first_undef {
        let byte = unsafe { *z.offset(i) };
        assert_eq!(byte, 0);
    }
    let v = unsafe { *z.offset(first_undef) };

    if v == 0 {
        println!("it is zero");
    }
}
