#![forbid(unsafe_code)]
use stack::Vector;
fn main() {
    let mut numbers = stack::ArrayVec::<[u16; 8]>::new();
    for x in [3u16,5,11] { numbers.push(x); }
    let last=numbers.pop().unwrap();
    assert_eq!(numbers.len(),2);
    assert_eq!(last,11);
    println!("{}",last);
}
