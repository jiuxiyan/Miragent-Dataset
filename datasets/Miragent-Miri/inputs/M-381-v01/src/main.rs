



#![allow(unnecessary_transmutes)]
fn main() {
    let c; c = 0xFFFFFFu32;
    assert!(std::char::from_u32(c).is_none());
    let c = unsafe { std::mem::transmute::<u32, char>(c) };
    let _x = c == 'x';
}
