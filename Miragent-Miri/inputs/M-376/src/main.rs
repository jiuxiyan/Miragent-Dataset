



#![allow(unnecessary_transmutes)]
fn main() {
    let b = unsafe { std::mem::transmute::<u8, bool>(2) };
    let _x = b == std::hint::black_box(true);
}
