#![allow(internal_features)]
#![feature(core_intrinsics, custom_mir)]

use std::intrinsics::mir::*;
use std::num::NonZero;
use std::ptr;





#[custom_mir(dialect = "runtime", phase = "optimized")]
fn f() -> NonZero<u32> {
    mir! {
        {
            let tmp = ptr::addr_of_mut!(RET);
            let ptr = tmp as *mut u32;
            *ptr = 0;
            Return()
        }
    }
}

fn main() {
    let f: fn() -> u32;
    f = unsafe { std::mem::transmute(self::f as fn() -> NonZero<u32>) };

    f();
}
