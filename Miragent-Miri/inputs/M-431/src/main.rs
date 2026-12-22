#![allow(deprecated, invalid_value)]


fn main() {


    let _val: [f32; 1] = unsafe { std::mem::uninitialized() };

}
