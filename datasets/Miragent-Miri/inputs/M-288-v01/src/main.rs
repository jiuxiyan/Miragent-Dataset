


use std::mem::transmute;

#[allow(mutable_transmutes)]
fn main() {
    struct Update { position: usize, byte_value: u8 }
    let update = Update { position: 4, byte_value: 42 };
    unsafe {
        let s = "this is a test";
        transmute::<&[u8], &mut [u8]>(s.as_bytes())[update.position] = update.byte_value;
    }
}
