




use std::fmt;

fn main() {

    let ptr: &dyn fmt::Display = &0;
    let debug_view: *const (dyn fmt::Debug + Send + Sync) = unsafe { std::mem::transmute(ptr) };


    let _ptr2 = debug_view as *const dyn fmt::Debug;
}
