


use std::mem::transmute;

#[allow(mutable_transmutes)]
fn main() {
    let (position, byte_value): (usize, u8) = (4, 42);
    unsafe {
        let bs = b"this is a test";
        transmute::<&[u8], &mut [u8]>(bs)[position] = byte_value;
    }
}
