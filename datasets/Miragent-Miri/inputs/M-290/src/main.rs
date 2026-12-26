#![feature(core_intrinsics, custom_mir)]
use std::intrinsics::mir::*;

#[custom_mir(dialect = "runtime")]
fn main() {
    mir! {
        let val: i32;
        {
            val = 42;
            StorageLive(val);
            Return()
        }
    }
}
