fn main() {
    let elements = [0i8; 4];
    let x = &elements as *const i8;
    let x = unsafe { x.offset(5) };
    panic!("this should never print: {:?}", x);
}
