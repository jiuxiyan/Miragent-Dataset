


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

    let mut repetitions = 0..20;
    while repetitions.next().is_some() {
        let foo = Foo { x: 42, y: 99 };
        let p: &i32 = unsafe { raw_to_ref(ptr::addr_of!(foo.x)) };
        let i = *p;
    }
}
