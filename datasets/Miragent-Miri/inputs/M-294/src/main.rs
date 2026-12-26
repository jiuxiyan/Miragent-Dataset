#![feature(explicit_tail_calls)]
#![allow(incomplete_features)]

fn main() {



    f(0);

}

fn f(x: u32) {
    let g = unsafe { std::mem::transmute::<fn(i32), fn(u32)>(g) };
    become g(x);
}

fn g(_: i32) {}
