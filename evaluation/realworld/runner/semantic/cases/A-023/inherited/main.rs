#![forbid(unsafe_code)]
fn main() {
    #[cfg(not(feature="generic"))]
    let mut values = stackvector::StackVec::<[i32; 8]>::new();
    #[cfg(feature="generic")]
    let mut values = stackvector::StackVec::<i32,8>::new();
    values.push(5); values.push(9);
    assert_eq!(values.len(),2);
    assert_eq!(values[0]+values[1],14);
    println!("{} {}",values[0],values[1]);
}
