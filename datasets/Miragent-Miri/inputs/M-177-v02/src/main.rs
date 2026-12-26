


fn main() {
    let owned_value = Box::new(0u32);
    let ptr = Box::into_raw(owned_value);

    unsafe {
        let _val = (1 as *mut u8).offset(ptr as isize);
    }
}
