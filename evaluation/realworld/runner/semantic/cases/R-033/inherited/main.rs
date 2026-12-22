#![forbid(unsafe_code)]
use imageproc::image::{GrayImage,Luma};use imageproc::contrast::{threshold,ThresholdType};
fn main() {
let im=GrayImage::from_vec(2,2,vec![4,110,200,250]).unwrap();let b=threshold(&im,110,ThresholdType::Truncate);assert_eq!(b.dimensions(),(2,2));assert_eq!(b.as_raw(),&vec![4u8,110,110,110]);
println!("checked");
}
