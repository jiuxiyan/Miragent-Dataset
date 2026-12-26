


unsafe fn test(mut x: Box<i32>, y: *const i32) -> i32 {

    *x = 5;
    std::mem::forget(x);
    *y


}

fn main() {
    unsafe {
        let mut v;
        v = 42;
        let ptr = &mut v as *mut i32;
        test(Box::from_raw(ptr), ptr);
    }
}
