fn main() {
    let x;
    x = &[0i32; 2];
    let x = x.as_ptr().wrapping_add(1);

    let _ = unsafe { x.byte_offset(usize::MAX as isize) };

    let _ = unsafe { x.byte_add(usize::MAX) };
}
