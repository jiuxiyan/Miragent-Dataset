
fn main() {
    unsafe {
        let x = &mut 0;
        let raw = x as *mut _;
        let x = &mut *x;
        let _y = &*x;
        let _val = *raw;
    }
}
