


fn main() {
    let initial_value = 42;
    let x = Box::new(initial_value);
    unsafe {
        let f = std::mem::transmute::<Box<i32>, fn()>(x);
        f()
    }
}
