


fn main() {
    let p = {
        let initial_value = 42;
        let b = Box::new(initial_value);
        &*b as *const i32
    };
    let x = unsafe { p.offset(42) };
    panic!("this should never print: {:?}", x);
}
