


#![feature(core_intrinsics)]
#![feature(custom_mir)]
#![feature(explicit_tail_calls)]
#![allow(incomplete_features)]

use std::intrinsics::mir::{mir, __internal_declare_basic_blocks};
use std::intrinsics::mir::{Call, Return, ReturnTo, UnwindContinue};

#[custom_mir(dialect = "runtime", phase = "optimized")]
fn main() {
    mir! {
        {
            let _x = 0;
            let ptr = &raw mut _x;


            Call(_x = myfun(ptr), ReturnTo(after_call), UnwindContinue())
        }

        after_call = {
            Return()
        }
    }
}

fn myfun(ptr: *mut i32) -> i32 {
    become myfun2(ptr)
}

fn myfun2(ptr: *mut i32) -> i32 {

    unsafe { ptr.write(0) };


    13
}
