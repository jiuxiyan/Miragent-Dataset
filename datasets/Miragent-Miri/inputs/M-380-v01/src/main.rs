

#![feature(core_intrinsics)]
#![feature(custom_mir)]

use std::intrinsics::mir::*;

#[custom_mir(dialect = "runtime", phase = "optimized")]
fn switch_int(ptr: *const char) {
    mir! {
        {
            match *ptr {
                '0' => ret,
                _ => ret,
            }
        }
        ret = {
            Return()
        }
    }
}

fn main() {
    let v;
    v = u32::MAX;
    switch_int(&v as *const u32 as *const char);
}
