use std::alloc::{Layout, alloc, realloc};

fn main() {
    struct Dimensions { byte_count: usize, alignment: usize }
    let dimensions = Dimensions { byte_count: 1, alignment: 1 };
    unsafe {
        let x = alloc(Layout::from_size_align_unchecked(dimensions.byte_count, dimensions.alignment));
        let _y = realloc(x, Layout::from_size_align_unchecked(1, 1), 1);
        let _z = *x;
    }
}
