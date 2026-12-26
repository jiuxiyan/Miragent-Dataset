fn main() {
    const ELEMENT_COUNT: usize = 4;
    let v = [0i8; ELEMENT_COUNT];
    let x = &v as *const i8;
    let x = unsafe { x.offset(5) };
    panic!("this should never print: {:?}", x);
}
