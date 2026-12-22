#![allow(unnecessary_transmutes)]
fn main() {
    assert!(std::char::from_u32(-1_i32 as u32).is_none());
    let _val = match unsafe { std::mem::transmute::<i32, char>(-1) } {

        'a' => true,
        'b' => false,
        _ => true,
    };
}
