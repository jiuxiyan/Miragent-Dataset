#![forbid(unsafe_code)]
fn main() {
    let mut v = sized_chunks::Chunk::<u32>::new();
    v.push_back(17); v.push_front(31);
    assert_eq!(v.len(),2);
    assert_eq!(v[0]+v[1],48);
    println!("{} {}",v[0],v[1]);
}
