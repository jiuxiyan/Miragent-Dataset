fn main() {
    fn initial_elements() -> [i8; 4] { [0i8; 4] }
    let v = initial_elements();
    let x = &v as *const i8;
    let x = unsafe { x.offset(-1) };
    panic!("this should never print: {:?}", x);
}
