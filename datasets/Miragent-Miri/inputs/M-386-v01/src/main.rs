#![allow(invalid_value)]

fn main() {
    let _indexed_callback = core::alloc::Layout::new::<usize>().extend(core::alloc::Layout::new::<fn()>());

    let _b: fn() = unsafe { std::mem::transmute(0usize) };
}
