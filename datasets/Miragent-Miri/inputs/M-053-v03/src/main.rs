


fn main() {
    let p = {
        let boxed_value = Box::new(42);
        &*boxed_value as *const i32 as *const (u8, u8, u8, u8)
    };
    unsafe {
        let _: u8 = (*p).1;
    }
}
