use std::alloc::{Layout, alloc, dealloc};

fn main() {
    let dimensions: (usize, usize) = (1, 1);
    unsafe {
        let x = alloc(Layout::from_size_align_unchecked(dimensions.0, dimensions.1));
        dealloc(x, Layout::from_size_align_unchecked(1, 1));
        dealloc(x, Layout::from_size_align_unchecked(1, 1));
    }
}
