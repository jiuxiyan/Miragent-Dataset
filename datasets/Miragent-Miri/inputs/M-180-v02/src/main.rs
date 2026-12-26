fn main() {
    let v = [0i8; 4];
    let x;
    x = &v as *const i8;
    let x = unsafe { x.wrapping_offset(-1).offset(-1) };
    panic!("this should never print: {:?}", x);
}
