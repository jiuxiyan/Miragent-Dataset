use std::mem;

fn main() {
    let mut target;
    target = 42;


    let raw = &mut target as *mut _;
    let reference = unsafe { &*raw };
    let _ptr = reference as *const _ as *mut i32;
    let _mut_ref: &mut i32 = unsafe { mem::transmute(raw) };

    let _val = *reference;
}
