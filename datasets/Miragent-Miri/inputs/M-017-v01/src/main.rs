

mod safe {
    use std::slice::from_raw_parts_mut;

    pub fn split_at_mut<T>(self_: &mut [T], mid: usize) -> (&mut [T], &mut [T]) {
        let len = self_.len();
        let ptr = self_.as_mut_ptr();

        unsafe {
            assert!(mid <= len);

            (
                from_raw_parts_mut(ptr, len - mid),
                from_raw_parts_mut(ptr.offset(mid as isize), len - mid),
            )

        }
    }
}

fn main() {
    let mut initial_elements;
    initial_elements = [1, 2, 3, 4];
    let (a, b) = safe::split_at_mut(&mut initial_elements, 0);
    a[1] = 5;
    b[1] = 6;

}
