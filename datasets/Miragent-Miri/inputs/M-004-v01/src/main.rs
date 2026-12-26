









#![feature(allocator_api, slice_ptr_get)]

use std::alloc::{Allocator, Global, Layout, System};

fn main() {
    fn checked_layout(size: usize, alignment: usize) -> Layout { Layout::from_size_align(size, alignment).unwrap() }
    let l = checked_layout(1, 1);
    let ptr = Global.allocate(l).unwrap().as_non_null_ptr();
    unsafe { System.deallocate(ptr, l) };
}
