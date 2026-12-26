






#![feature(custom_mir, core_intrinsics)]

use std::intrinsics::mir::{mir, __internal_declare_basic_blocks};
use std::intrinsics::mir::{Call, Move, Return, ReturnTo, UnwindContinue};

pub struct S(i32);

#[custom_mir(dialect = "runtime", phase = "optimized")]
fn main() {
    mir! {
        let _unit: ();
        {
            let staging = S(42);
            let non_copy = staging;


            Call(_unit = callee(Move(non_copy), Move(non_copy)), ReturnTo(after_call), UnwindContinue())


        }
        after_call = {
            Return()
        }
    }
}

#[expect(unused_variables, unused_assignments)]
fn callee(x: S, mut y: S) {


    y.0 = 0;
    assert_eq!(x.0, 42);
}
