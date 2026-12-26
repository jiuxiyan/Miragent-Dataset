
#![feature(explicit_tail_calls)]
#![allow(incomplete_features)]

fn main() {
    let entry_point: extern "C" fn() = f;
    let f = unsafe { std::mem::transmute::<extern "C" fn(), fn()>(entry_point) };
    become f();
}

extern "C" fn f() {}
