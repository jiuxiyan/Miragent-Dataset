


fn main() {
    let p = {
        let b;
        b = Box::new(42);
        &*b as *const i32 as *const (u8, u8, u8, u8)
    };
    unsafe {
        let _ = (*p).1;
    }
}
