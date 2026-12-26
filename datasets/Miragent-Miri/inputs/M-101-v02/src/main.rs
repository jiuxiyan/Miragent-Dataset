




use std::fmt;

fn main() {

    let ptr: &dyn fmt::Display;
    ptr = &0;
    let ptr: *const (dyn fmt::Debug + Send + Sync) = unsafe { std::mem::transmute(ptr) };


    let _ptr2 = ptr as *const dyn fmt::Debug;
}
