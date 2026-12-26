#[allow(deref_nullptr)]
fn main() {
    let x: i32;
    x = unsafe { *std::ptr::null() };
    panic!("this should never print: {}", x);
}
