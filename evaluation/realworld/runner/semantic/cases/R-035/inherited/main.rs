#![forbid(unsafe_code)]
use ms3d::{Header,KeyFrameData};
fn main() {
let k=KeyFrameData{animation_fps:30.,current_time:0.5,total_frames:60};let mut x=k.clone();x.current_time+=0.25;assert_eq!(k.current_time,0.5);assert_eq!(x.current_time,0.75);assert_eq!(x.total_frames,60);
println!("checked");
}
