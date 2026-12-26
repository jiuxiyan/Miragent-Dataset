



fn main() {
    let mut x;
    x = 42;
    let raw = &mut x as *mut i32 as usize as *mut i32;
    let _ptr = &mut x;
    unsafe {
        *raw = 13;
    }
}
