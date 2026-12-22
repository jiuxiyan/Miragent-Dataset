#![forbid(unsafe_code)]
use fast_float2::{parse,parse_partial};
fn main() {
let (v,n)=parse_partial::<f64,_>("12.50kg").unwrap();assert_eq!((v,n),(12.5,5));assert_eq!(parse::<f64,_>("-0.0").unwrap().to_bits(),(-0.0f64).to_bits());
println!("checked");
}
