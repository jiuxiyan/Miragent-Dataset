


fn main() {
    let x;
    x = Box::new(42);
    unsafe {
        let f = std::mem::transmute::<Box<i32>, fn()>(x);
        f()
    }
}
