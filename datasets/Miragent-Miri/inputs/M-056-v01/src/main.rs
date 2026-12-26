



fn main() {
    let ptr = {
        let x; x = 0usize;
        &x as *const usize
    };
    unsafe {
        dbg!(*ptr);
    }
}
