fn main() {
    let source_elements = &[0i32; 2];
    let x = source_elements.as_ptr().wrapping_add(1);

    let _ = unsafe { x.byte_offset(usize::MAX as isize) };

    let _ = unsafe { x.byte_add(usize::MAX) };
}
