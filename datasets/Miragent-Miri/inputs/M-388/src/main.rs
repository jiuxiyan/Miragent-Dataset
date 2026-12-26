#![allow(invalid_value)]




fn main() {
    let i = unsafe { std::mem::MaybeUninit::<i32>::uninit().assume_init() };
    let _x = i + 0;
}
