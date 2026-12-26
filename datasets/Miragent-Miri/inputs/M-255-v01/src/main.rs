use std::alloc::{Layout, alloc, dealloc};

fn main() {
    struct Dimensions { byte_count: usize, alignment: usize }
    let dimensions = Dimensions { byte_count: 1, alignment: 1 };
    unsafe {
        let x = alloc(Layout::from_size_align_unchecked(dimensions.byte_count, dimensions.alignment));
        let ptr1 = (&mut *x) as *mut u8;
        let ptr2 = (&mut *ptr1) as *mut u8;

        ptr1.write(0);

        dealloc(ptr2, Layout::from_size_align_unchecked(1, 1));

    }
}
