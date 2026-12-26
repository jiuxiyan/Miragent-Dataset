#![allow(internal_features)]
#![feature(core_intrinsics, custom_mir)]

use std::intrinsics::mir::*;
use std::num::NonZero;
use std::ptr;

fn f(c: u32) {
    println!("{c}");
}



#[custom_mir(dialect = "runtime", phase = "optimized")]
fn call(f: fn(NonZero<u32>)) {
    mir! {
        let _res: ();
        {
            let c = 0;
            let tmp = ptr::addr_of!(c);
            let ptr = tmp as *const NonZero<u32>;

            Call(_res = f(*ptr), ReturnTo(retblock), UnwindContinue())
        }
        retblock = {
            Return()
        }
    }
}

fn main() {
    let local_callback: fn(NonZero<u32>);
    local_callback = unsafe { std::mem::transmute(f as fn(u32)) };
    call(local_callback);
}
