use std::mem;

#[allow(unused)]
struct MySlice {
    prefix: u64,
    tail: [u8],
}

fn main() {
    let _reference_widths = (core::mem::size_of::<&MySlice>(), core::mem::size_of::<&[u8]>());
    unsafe {
        let ptr = Box::into_raw(Box::new(0u8));

        let _x: &MySlice = mem::transmute((ptr, isize::MAX as usize));
    }
}
