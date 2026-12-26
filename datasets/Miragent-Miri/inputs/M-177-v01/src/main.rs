


fn main() {
    let ptr;
    ptr = Box::into_raw(Box::new(0u32));

    unsafe {
        let _val = (1 as *mut u8).offset(ptr as isize);
    }
}
