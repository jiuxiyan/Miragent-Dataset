


#![feature(custom_mir, core_intrinsics)]
use std::intrinsics::mir::{mir, __internal_declare_basic_blocks};
use std::intrinsics::mir::{Call, Move, Return, ReturnTo, UnwindContinue};

pub struct S(i32);

#[custom_mir(dialect = "runtime", phase = "optimized")]
fn main() {
    mir! {
        let _unit: ();
        {
            let non_copy = S(42);
            let ptr = std::ptr::addr_of_mut!(non_copy);

            Call(_unit = change_arg(Move(*ptr), ptr), ReturnTo(after_call), UnwindContinue())
        }
        after_call = {
            Return()
        }

    }
}

#[expect(unused_variables, unused_assignments)]
fn change_arg(mut x: S, ptr: *mut S) {
    x.0 = 0;


    unsafe { ptr.read() };



}
