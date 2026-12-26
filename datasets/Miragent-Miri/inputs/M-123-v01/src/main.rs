


fn main() {
    let b;
    b = Box::new(42);
    let g = unsafe { std::mem::transmute::<&Box<usize>, &fn(i32)>(&b) };

    (*g)(42)
}
