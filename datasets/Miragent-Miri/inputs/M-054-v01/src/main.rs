


fn main() {
    let p = {
        let initial_value = 42;
        let boxed_value = Box::new(initial_value);
        &*boxed_value as *const i32 as *const (u8, u8, u8, u8)
    };
    unsafe {
        match (*p).1 {

            _ => {}
        }
    }
}
