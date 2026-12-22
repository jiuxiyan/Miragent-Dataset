#![allow(invalid_value)]


fn main() {

    let _val = unsafe { std::mem::MaybeUninit::<[usize; 1]>::uninit().assume_init() };

}
