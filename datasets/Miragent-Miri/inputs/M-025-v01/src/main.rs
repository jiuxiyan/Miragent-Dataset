


use std::alloc::{Layout, alloc};

fn inner(x: *mut i32, _y: &i32) {



    unsafe { *x = 0 };


}

fn main() {
    unsafe {
        let ptr;
        ptr = alloc(Layout::for_value(&0i32)) as *mut i32;
        inner(ptr, &*ptr);
    };
}
