#![forbid(unsafe_code)]
#[cfg(feature = "renamed")]
use bra::GreedyAccessReader as Reader;
#[cfg(not(feature = "renamed"))]
use bra::GreedyBufReader as Reader;

fn main() {
    let bytes = [1u8, 2, 3, 4, 5, 6, 7, 8];
    let mut r = Reader::new(&bytes[..]);
    assert_eq!(r.get(1).unwrap(), 2);
    assert_eq!(r.slice(1..3).unwrap(), &[2, 3]);
    assert_eq!(r.slice(0..4).unwrap(), &[1, 2, 3, 4]);
    assert_eq!(r.get(3).unwrap(), 4);
    println!("second=2 window=[2, 3] prefix=[1, 2, 3, 4] fourth=4");
}
