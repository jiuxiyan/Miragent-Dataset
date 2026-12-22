#![forbid(unsafe_code)]
use direct_ring_buffer::create_ring_buffer;
fn main() {
let(mut p,mut c)=create_ring_buffer::<u16>(4);for n in 1..10{assert!(p.write_element(n));assert_eq!(c.available(),1);assert_eq!(c.read_element(),Some(n));assert_eq!(c.available(),0);}
println!("checked");
}
