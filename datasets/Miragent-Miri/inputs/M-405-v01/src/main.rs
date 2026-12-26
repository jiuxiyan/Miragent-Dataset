use std::{fmt, mem};

fn main() {
    let concrete_ref = &0;
    let x: &dyn Send = concrete_ref;
    let _y: *const dyn fmt::Debug = unsafe { mem::transmute(x) };
}
