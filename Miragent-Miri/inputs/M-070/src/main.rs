#[allow(deref_nullptr)]
fn main() {
    let x: i32 = unsafe { *std::ptr::null() };
    panic!("this should never print: {}", x);
}
