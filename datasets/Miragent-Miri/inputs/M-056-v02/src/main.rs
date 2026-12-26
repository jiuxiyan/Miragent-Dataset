



fn main() {
    let ptr = {
        let local_value = 0usize;
        &local_value as *const usize
    };
    unsafe {
        dbg!(*ptr);
    }
}
