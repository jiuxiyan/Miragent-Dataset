#![feature(core_intrinsics, custom_mir)]
use std::intrinsics::mir::{mir, __internal_declare_basic_blocks};
use std::intrinsics::mir::{Return, StorageLive};

#[custom_mir(dialect = "runtime")]
fn main() {
    mir! {
        let val: i32;
        let _val2: i32;
        {
            StorageLive(val);
            val = 42;
            StorageLive(val);
            _val2 = val;
            Return()
        }
    }
}
