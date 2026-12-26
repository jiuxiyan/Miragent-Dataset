
#![feature(core_intrinsics)]
#![feature(custom_mir)]

use std::intrinsics::mir::*;
use std::sync::atomic::Ordering::*;
use std::sync::atomic::*;
use std::thread::JoinHandle;

static P: AtomicPtr<u8> = AtomicPtr::new(core::ptr::null_mut());

fn spawn_thread() -> JoinHandle<()> {
    std::thread::spawn(|| {
        while P.load(Relaxed).is_null() {
            std::hint::spin_loop();
        }
        unsafe {

            let ptr = P.load(Relaxed);
            *ptr = 127;

        }
    })
}

fn finish(t: JoinHandle<()>, val_ptr: *mut u8) {
    P.store(val_ptr, Relaxed);


    let join_result = t.join();
    join_result.unwrap();


    assert_eq!(unsafe { *val_ptr }, 127);
}

#[custom_mir(dialect = "runtime", phase = "optimized")]
fn main() {
    mir! {
        let t;
        let val;
        let val_ptr;
        let _ret;
        {
            Call(t = spawn_thread(), ReturnTo(after_spawn), UnwindContinue())
        }
        after_spawn = {

            StorageLive(val);

            val_ptr = &raw mut val;
            Call(_ret = finish(t, val_ptr), ReturnTo(done), UnwindContinue())
        }
        done = {
            Return()
        }
    }
}
