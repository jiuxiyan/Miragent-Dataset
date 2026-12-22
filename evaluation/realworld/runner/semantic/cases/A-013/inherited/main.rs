#![forbid(unsafe_code)]
use flatbuffers::FlatBufferBuilder;
fn main() {
let mut f=FlatBufferBuilder::new();let v=f.create_string("first");f.finish(v,None);let saved=f.finished_data().to_vec();f.reset();let x=f.create_string("second");f.finish(x,None);assert!(saved.windows(5).any(|b|b==b"first"));assert!(f.finished_data().windows(6).any(|b|b==b"second"));
println!("checked");
}
