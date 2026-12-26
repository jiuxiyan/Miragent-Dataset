#![feature(core_intrinsics)]
#![feature(custom_mir)]

use std::intrinsics::mir::*;




#[custom_mir(dialect = "runtime", phase = "optimized")]
fn self_copy(ptr1: *mut [i32; 4], ptr2: *mut [i32; 4]) {
    mir! {
        {
            *ptr1 = *ptr2;
            Return()
        }
    }
}

fn main() {
    let mut x;
    x = [0; 4];
    let ptr = std::ptr::addr_of_mut!(x);
    self_copy(ptr, ptr);
}
