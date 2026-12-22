#![forbid(unsafe_code)]
// Evaluator-owned normal client. Controlled substitutions act only on returned data.
fn inspect<T: std::cmp::PartialEq + std::fmt::Debug>(n: u32, got: T, want: T, alternative: T) {
    let inject = std::env::args().nth(1).and_then(|x| x.parse::<u32>().ok()) == Some(n);
    let seen = if inject { alternative } else { got };
    if seen != want {
        eprintln!("mismatch\t{}\t{:?}", n, seen);
        std::process::exit(71);
    }
    println!("ok\t{}\t{:?}", n, seen);
}
macro_rules! observe {
    ($number:expr, $measured:expr, $reference:expr, $contrast:expr $(,)?) => {
        inspect($number, $measured, $reference, $contrast)
    };
}

#[cfg(feature = "adapt")]
use bra::GreedyAccessReader as Reader;
#[cfg(not(feature = "adapt"))]
use bra::GreedyBufReader as Reader;
use std::io::{self, Cursor, Read};
struct Once(bool, Cursor<Vec<u8>>);
impl Read for Once {
    fn read(&mut self, b: &mut [u8]) -> io::Result<usize> {
        if !self.0 {
            self.0 = true;
            return Err(io::Error::from(io::ErrorKind::WouldBlock));
        }
        self.1.read(b)
    }
}
fn main() {
    let mut reader = Reader::new(Once(false, Cursor::new(b"clementine".to_vec())));
    let transient = reader.get(0).err().map(|x| x.kind());
    let mut reader = Reader::new(reader.into_inner());
    let s = reader.slice(2..6).unwrap().to_vec();
    observe!(
        1,
        (transient, s, reader.get(0).unwrap()),
        (Some(io::ErrorKind::WouldBlock), b"emen".to_vec(), b'c'),
        (Some(io::ErrorKind::WouldBlock), b"ment".to_vec(), b'l')
    );
}
