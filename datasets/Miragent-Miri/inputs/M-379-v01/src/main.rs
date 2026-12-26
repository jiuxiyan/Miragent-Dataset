

#![feature(core_intrinsics)]
#![feature(custom_mir)]

use std::intrinsics::mir::*;

#[custom_mir(dialect = "runtime", phase = "optimized")]
fn cast(ptr: *const char) -> u32 {
    mir! {
        {
            RET = *ptr as u32;
            Return()
        }
    }
}

fn main() {
    let v;
    v = u32::MAX;
    cast(&v as *const u32 as *const char);
}
