#![feature(never_type)]
use std::mem::{forget, transmute};

fn main() {
    unsafe {
        let x: Box<!>;
        x = transmute(&mut 42);
        forget(x);
    }
}
