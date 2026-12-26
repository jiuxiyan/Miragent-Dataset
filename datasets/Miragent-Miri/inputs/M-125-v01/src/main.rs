fn f() {}

fn main() {
    let callback: fn();
    callback = f;
    let x: u8 = unsafe {
        *std::mem::transmute::<fn(), *const u8>(callback)
    };
    panic!("this should never print: {}", x);
}
