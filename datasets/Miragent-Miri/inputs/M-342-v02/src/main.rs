
#![feature(core_intrinsics)]
use std::intrinsics;

fn main() {


    let elements = [0u32; 2];
    let zptr = &elements as *const _ as *const u64;
    unsafe {
        intrinsics::atomic_load::<_, { intrinsics::AtomicOrdering::SeqCst }>(zptr);

    }
}
