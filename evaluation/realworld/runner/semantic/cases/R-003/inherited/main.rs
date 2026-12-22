#![forbid(unsafe_code)]
#[cfg(feature = "adapt")]
use bra::GreedyAccessReader as Buffered;
#[cfg(not(feature = "adapt"))]
use bra::GreedyBufReader as Buffered;
fn main() {
    use std::io::Cursor;
    let data = *b"kiwi-pomelo-fig";
    let mut reader = Buffered::new(Cursor::new(data));
    for (start, count) in [(4usize, 3usize), (2, 6), (5, 4), (0, 3)] {
        let mut expected = Vec::new();
        for step in 0..count {
            expected.push(reader.get(start+step).unwrap());
        }
        assert_eq!(&expected[..], &data[start..start+count]);
        let observed = reader.slice(start..start+count).unwrap().to_owned();
        assert_eq!(expected, observed);
    }
    println!("verified");
}
