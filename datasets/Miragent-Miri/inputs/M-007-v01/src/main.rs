use std::alloc::{Layout, alloc, dealloc, realloc};

fn main() {
    let (byte_count, alignment): (usize, usize) = (1, 1);
    unsafe {
        let x = alloc(Layout::from_size_align_unchecked(byte_count, alignment));
        dealloc(x, Layout::from_size_align_unchecked(1, 1));
        let _z = realloc(x, Layout::from_size_align_unchecked(1, 1), 1);
    }
}
