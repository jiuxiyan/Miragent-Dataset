



fn main() {
    let updates: (u8, u8) = (6u8, 0);
    unsafe {
        let mut root = updates.0;
        let mref = &mut root;
        let ptr = mref as *mut u8;
        *ptr = updates.1;
        assert_eq!(root, 0);
        *ptr = updates.1;
    }
}
