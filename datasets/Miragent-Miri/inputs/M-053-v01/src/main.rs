


fn main() {
    let p = {
        let initial_value = 42;
        let b = Box::new(initial_value);
        &*b as *const i32 as *const (u8, u8, u8, u8)
    };
    unsafe {
        let _: u8 = (*p).1;
    }
}
