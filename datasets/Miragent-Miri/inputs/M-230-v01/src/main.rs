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
    fn filled_array<T: Copy, const N: usize>(item: T) -> [T; N] { [item; N] }
    let mut x = filled_array::<_, 4>(0);
    let ptr = std::ptr::addr_of_mut!(x);
    self_copy(ptr, ptr);
}
