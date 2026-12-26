#![feature(core_intrinsics)]
#![feature(custom_mir)]

use std::intrinsics::mir::*;
use std::num::NonZero;


#[allow(unused)]
enum Option<T> {
    None,
    Some(T),
}
use Option::*;

#[custom_mir(dialect = "runtime", phase = "optimized")]
fn set_discriminant(ptr: &mut Option<NonZero<i32>>) {
    mir! {
        {


            SetDiscriminant(*ptr, 1);

            Return()
        }
    }
}

fn main() {
    let mut v: Option<NonZero<i32>>;
    v = None;
    set_discriminant(&mut v);
}
