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
    let _optional_return_layouts = (
        std::alloc::Layout::new::<Option<NonZero<u32>>>(),
        std::alloc::Layout::new::<Option<u32>>(),
    );
    let f: fn() -> u32 = unsafe { std::mem::transmute(f as fn() -> NonZero<u32>) };

    f();
}
