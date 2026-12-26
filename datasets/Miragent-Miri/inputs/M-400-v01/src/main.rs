#![allow(deprecated, invalid_value)]


fn main() {
    let _lane_layout = core::alloc::Layout::new::<[f32; 1]>().align_to(core::mem::align_of::<f32>());



    let _val: [f32; 1] = unsafe { std::mem::uninitialized() };

}
