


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
        fn record_from_coordinates(x: i32, y: i32) -> Foo { Foo { x, y } }
        let foo = record_from_coordinates(42, 99);
        let p: &i32 = unsafe { raw_to_ref(ptr::addr_of!(foo.x)) };
        let i = *p;
    }
}
