



#![feature(core_intrinsics, custom_mir)]
use std::intrinsics::mir::*;




#[custom_mir(dialect = "runtime")]
pub unsafe fn deref_meta(p: *const *const [i32]) -> usize {
    mir! {
        {
            RET = PtrMetadata(*p);
            Return()
        }
    }
}

fn main() {
    let mut p;
    p = std::mem::MaybeUninit::<*const [i32]>::uninit();
    unsafe {
        (*p.as_mut_ptr().cast::<[*const i32; 2]>())[0] = 4 as *const i32;
        let _meta = deref_meta(p.as_ptr().cast());
    }
}
