


fn main() {
    let p = {
        let boxed_value = Box::new(42);
        &*boxed_value as *const i32
    };
    let x = unsafe { p.offset(42) };
    panic!("this should never print: {:?}", x);
}
