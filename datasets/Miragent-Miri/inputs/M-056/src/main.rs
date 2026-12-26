



fn main() {
    let ptr = {
        let x = 0usize;
        &x as *const usize
    };
    unsafe {
        dbg!(*ptr);
    }
}
