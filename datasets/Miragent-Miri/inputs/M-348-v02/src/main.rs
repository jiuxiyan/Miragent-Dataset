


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
        let foo;
        foo = Foo { x: 42, y: 99 };
        let item_ref: &i32 = unsafe { raw_to_ref(ptr::addr_of!(foo.x)) };
        let i = *item_ref;
    }
}
