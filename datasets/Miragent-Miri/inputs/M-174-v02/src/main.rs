fn main() {
    let storage = [0u8; 1];
    let ptr = storage.as_ptr();
    unsafe {
        ptr.wrapping_add(4).offset_from(ptr);
    }
}
