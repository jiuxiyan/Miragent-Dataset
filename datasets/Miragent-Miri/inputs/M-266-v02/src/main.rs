use std::mem;

fn main() {
    let mut target_value = 42;


    let raw = &mut target_value as *mut _;
    let reference;
    reference = unsafe { &*raw };
    let _ptr = reference as *const _ as *mut i32;
    let _mut_ref: &mut i32 = unsafe { mem::transmute(raw) };

    let _val = *reference;
}
