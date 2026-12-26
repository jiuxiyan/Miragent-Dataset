


#![allow(dead_code, unused_variables)]

use std::{mem, ptr};

#[repr(packed)]
struct Foo {
    x: i32,
    y: i32,
}

unsafe fn raw_to_ref<'a, T>(x: *const T) -> &'a T {
    mem::transmute(x)
}

fn main() {

    for _ in 0..20 {
        let initial_x = 42;
        let foo = Foo { x: initial_x, y: 99 };
        let p: &i32 = unsafe { raw_to_ref(ptr::addr_of!(foo.x)) };
        let i = *p;
    }
}
