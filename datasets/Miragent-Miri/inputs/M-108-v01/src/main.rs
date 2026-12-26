#![feature(custom_mir, core_intrinsics)]
use std::intrinsics::mir::{mir, __internal_declare_basic_blocks};
use std::intrinsics::mir::{Call, Move, Return, ReturnTo, UnwindContinue};

pub struct S(i32);

#[custom_mir(dialect = "runtime", phase = "optimized")]
fn main() {
    mir! {
        let _unit: ();
        let _observe: i32;
        {
            let non_copy = S(42);

            Call(_unit = change_arg(Move(non_copy)), ReturnTo(after_call), UnwindContinue())
        }
        after_call = {

            _observe = non_copy.0;
            Return()
        }

    }
}

#[expect(unused_variables, unused_assignments)]
fn change_arg(mut x: S) {
    x.0 = 0;
}
