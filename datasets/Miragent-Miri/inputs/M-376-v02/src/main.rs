



#![allow(unnecessary_transmutes)]
fn main() {
    let _x = (unsafe { std::mem::transmute::<u8, bool>(2) }) == std::hint::black_box(true);
}
