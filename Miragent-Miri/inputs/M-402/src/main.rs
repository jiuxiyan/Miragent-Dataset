#![allow(invalid_value)]

fn main() {

    let _val = unsafe { std::mem::MaybeUninit::<[*const u8; 1]>::uninit().assume_init() };

}
