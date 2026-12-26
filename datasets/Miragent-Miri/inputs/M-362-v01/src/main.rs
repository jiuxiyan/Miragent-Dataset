#![feature(core_intrinsics)]
#![feature(custom_mir)]

use std::intrinsics::mir::{mir, __internal_declare_basic_blocks};
use std::intrinsics::mir::Return;
use std::ptr;

#[repr(C)]
struct S(u8, u16);

#[custom_mir(dialect = "runtime", phase = "optimized")]
fn main() {
    mir! {
        let s: S;
        let sptr;
        let sptr2;
        let _val;
        {
            sptr = ptr::addr_of_mut!(s);
            sptr2 = sptr as *mut [u8; 4];
            *sptr2 = [0; 4];
            *sptr = S(0, 0);
            _val = *sptr2;

            Return()
        }
    }
}
