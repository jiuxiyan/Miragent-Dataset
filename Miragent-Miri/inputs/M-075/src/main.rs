fn main() {
    let mut v: Vec<u16> = vec![1, 2];

    unsafe { *v.as_mut_ptr().wrapping_byte_add(5) = 0 };
}
