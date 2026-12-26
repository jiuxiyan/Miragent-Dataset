
fn main() {
    let v: Vec<u8> = Vec::with_capacity(10);
    let undef = unsafe { *v.as_ptr().add(5) };
    let x; x = undef + 1;
    panic!("this should never print: {}", x);
}
