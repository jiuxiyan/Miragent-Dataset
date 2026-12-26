



#![feature(core_intrinsics, custom_mir)]
use std::intrinsics::mir::*;




#[custom_mir(dialect = "runtime")]
pub unsafe fn deref_meta(p: *const *const i32) -> () {
    mir! {
        {
            RET = PtrMetadata(*p);
            Return()
        }
    }
}

fn main() {


    let p;
    p = std::mem::MaybeUninit::<*const i32>::uninit();
    unsafe {
        let _meta = deref_meta(p.as_ptr());
    }
}
