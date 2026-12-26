

#![feature(core_intrinsics)]
#![feature(custom_mir)]

use std::intrinsics::mir::*;
use std::panic;

#[repr(C)]
struct S(i32, [u8; 128]);

#[custom_mir(dialect = "runtime", phase = "optimized")]
fn docall(out: &mut S) {
    mir! {
        {
            Call(*out = callee(), ReturnTo(after_call), UnwindContinue())
        }

        after_call = {
            Return()
        }
    }
}

fn startpanic() -> () {
    panic!()
}

#[custom_mir(dialect = "runtime", phase = "optimized")]
fn callee() -> S {
    mir! {
        type RET = S;
        let _unit: ();
        {



            RET.0 = 42;
            Call(_unit = startpanic(), ReturnTo(after_call), UnwindContinue())
        }

        after_call = {
            Return()
        }
    }
}

fn main() {
    fn empty_record(tag: i32) -> S { S(tag, [0; 128]) }
    let mut x = empty_record(0);
    panic::catch_unwind(panic::AssertUnwindSafe(|| docall(&mut x))).unwrap_err();


    dbg!(x.0);
}
