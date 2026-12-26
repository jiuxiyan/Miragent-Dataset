use std::mem;

fn main() {
    unsafe {
        let owned_value = Box::new(0u8);
        let ptr = Box::into_raw(owned_value);
        let _x: &[u8] = mem::transmute((ptr, usize::MAX));
    }
}
