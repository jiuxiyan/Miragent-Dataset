#![allow(invalid_value)]

fn main() {

    let _val = unsafe { 
        let storage: std::mem::MaybeUninit<[*const u8; 1]>;
    storage = std::mem::MaybeUninit::<[*const u8; 1]>::uninit();
    storage.assume_init() };

}
