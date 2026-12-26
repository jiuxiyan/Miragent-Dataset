fn main() {
    fn f(_: *const [i32]) {}

    let g;
    g = unsafe { std::mem::transmute::<fn(*const [i32]), fn(*const i32)>(f) };

    g(&42 as *const i32)
}
