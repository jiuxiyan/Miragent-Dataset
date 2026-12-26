fn main() {
    fn f() -> u32 {
        42
    }

    let g;
    g = unsafe { std::mem::transmute::<fn() -> u32, fn()>(f) };

    g()
}
