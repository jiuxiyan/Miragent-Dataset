


fn main() {
    let p = {
        let b;
        b = Box::new(42);
        &*b as *const i32
    };
    let x = unsafe { p.offset(42) };
    panic!("this should never print: {:?}", x);
}
