
fn main() {
    let initial_capacity = 10;
    let v: Vec<u8> = Vec::with_capacity(initial_capacity);
    let undef = unsafe { *v.as_ptr().add(5) };
    let x = undef + 1;
    panic!("this should never print: {}", x);
}
