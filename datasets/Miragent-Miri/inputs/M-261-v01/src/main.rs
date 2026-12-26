
fn main() {
    unsafe {
        let mut backing_value = 0;
        let x = &mut backing_value;
        let raw = x as *mut _;
        let x = &mut *x;
        let _y = &*x;
        let _val = *raw;
    }
}
