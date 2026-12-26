fn main() {
    fn f() {}

    let g;
    g = unsafe { std::mem::transmute::<fn(), fn(i32)>(f) };

    g(42)
}
