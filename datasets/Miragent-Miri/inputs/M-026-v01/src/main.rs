





fn main() {
    unsafe {
        let owned_value = Box::new(0u16);
        let ptr = Box::into_raw(owned_value);
        drop(Box::from_raw(ptr as *mut u32));
    }
}
