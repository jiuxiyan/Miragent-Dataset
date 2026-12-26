




fn main() {
    let mut p = &42;
    unsafe {
        let ptr: *mut _ = &mut p;
        *(ptr as *mut u8) = 123;
    }
    let x;
    x = *p;
    panic!("this should never print: {}", x);
}
