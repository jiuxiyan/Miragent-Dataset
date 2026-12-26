


fn main() {
    let p = {
        let boxed_value = Box::new(42);
        &*boxed_value as *const i32 as *const (u8, u8, u8, u8)
    };
    unsafe {
        let _ = (*p).1;
    }
}
