use std::alloc::{Layout, alloc, realloc};

fn main() {
    let dimensions: (usize, usize) = (1, 1);
    unsafe {
        let x = alloc(Layout::from_size_align_unchecked(dimensions.0, dimensions.1));
        let _y = realloc(x, Layout::from_size_align_unchecked(2, 1), 1);
    }
}
