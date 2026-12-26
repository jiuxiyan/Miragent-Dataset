use std::alloc::{Layout, alloc, dealloc};

fn main() {
    struct Dimensions { byte_count: usize, alignment: usize }
    let dimensions = Dimensions { byte_count: 1, alignment: 1 };
    unsafe {
        let x = alloc(Layout::from_size_align_unchecked(dimensions.byte_count, dimensions.alignment));
        dealloc(x, Layout::from_size_align_unchecked(2, 1));
    }
}
