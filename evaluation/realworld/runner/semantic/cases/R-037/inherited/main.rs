#![forbid(unsafe_code)]
use rustdx::bytes_helper::*;
fn main() {
let bytes=[17u8,0,0,128,63,87];assert_eq!(into_arr4(&bytes,1),[0,0,128,63]);assert_eq!(f32_from_le_bytes(&bytes,1),1.0);assert_eq!(u8_from_le_bytes(&bytes,5),87);
println!("checked");
}
