#![feature(core_intrinsics, custom_mir)]
use std::intrinsics::mir::{mir, __internal_declare_basic_blocks};
use std::intrinsics::mir::Return;
use std::intrinsics::mir::StorageLive;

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
