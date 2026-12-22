#![forbid(unsafe_code)]
fn main() {
    #[cfg(not(feature="generic"))]
    let mut q = array_queue::ArrayQueue::<[u32; 8]>::new();
    #[cfg(feature="generic")]
    let mut q = array_queue::ArrayQueue::<u32,8>::new();
    for x in [21u32,34] {
        #[cfg(not(feature="generic"))]
        assert!(q.push_back(&x).is_ok());
        #[cfg(feature="generic")]
        assert!(q.push_back(x).is_ok());
    }
    let first = q.pop_front().unwrap();
    assert_eq!(q.len(),1);
    let second = q.pop_front().unwrap();
    assert_eq!([first,second],[21,34]);
    assert!(q.is_empty());
    println!("{} {}",first,second);
}
