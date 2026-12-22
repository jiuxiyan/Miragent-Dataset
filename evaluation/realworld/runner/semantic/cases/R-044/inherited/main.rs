#![forbid(unsafe_code)]
use xmas_elf::header::{Class,Data};
fn main() {
let endian=[Data::BigEndian,Data::LittleEndian,Data::BigEndian];let n=endian.iter().filter(|v|matches!(v,Data::BigEndian)).count();assert_eq!(n,2);assert_ne!(endian[0],endian[1]);
println!("checked");
}
