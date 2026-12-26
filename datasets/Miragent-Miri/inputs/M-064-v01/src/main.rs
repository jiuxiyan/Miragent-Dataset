fn main() {
    let v: Vec<u16>;
    v = vec![1, 2];

    let x = unsafe { *v.as_ptr().wrapping_byte_add(5) };
    panic!("this should never print: {}", x);
}
