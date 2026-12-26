use std::mem;

#[allow(unused)]
struct MySlice {
    prefix: u64,
    tail: [u8],
}

fn main() {
    unsafe {
        let ptr;
        ptr = Box::into_raw(Box::new(0u8));

        let _x: &MySlice = mem::transmute((ptr, isize::MAX as usize));
    }
}
