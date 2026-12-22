#![forbid(unsafe_code)]
use ash::vk;
fn main() {
let a=vk::Extent2D{width:600,height:400};let mut b=a;b.width+=40;assert_eq!((a.width,b.width,b.height),(600,640,400));
println!("checked");
}
