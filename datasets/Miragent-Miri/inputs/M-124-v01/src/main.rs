


fn main() {
    let g;
    g = unsafe { std::mem::transmute::<usize, fn(i32)>(42) };

    g(42)
}
