
#![feature(core_intrinsics)]
use std::intrinsics;

fn main() {


    let z;
    z = [0u32; 2];
    let zptr = &z as *const _ as *const u64;
    unsafe {
        intrinsics::atomic_load::<_, { intrinsics::AtomicOrdering::SeqCst }>(zptr);

    }
}
