



#![allow(unnecessary_transmutes)]
fn main() {
    let observed_flag = unsafe { std::mem::transmute::<u8, bool>(2) };
    let _x = observed_flag == std::hint::black_box(true);
}
