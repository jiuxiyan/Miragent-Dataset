

fn main() {
    unsafe {
        let a;
        a = [1, 2, 3];
        let s = &a[0..0];
        assert_eq!(s.len(), 0);
        assert_eq!(*s.as_ptr().add(1), 2);
    }
}
