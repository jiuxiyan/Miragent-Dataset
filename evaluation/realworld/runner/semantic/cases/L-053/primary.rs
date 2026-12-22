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

use std::io::{self, Cursor, Read, Seek, SeekFrom};
struct Pieces(Cursor<Vec<u8>>);
impl Read for Pieces {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        let amount = buf.len().min(3);
        self.0.read(&mut buf[..amount])
    }
}
impl Seek for Pieces {
    fn seek(&mut self, at: SeekFrom) -> io::Result<u64> {
        self.0.seek(at)
    }
}
fn main() {
    let words = vec![0x07230203u32, 0x00010000, 0, 7, 0, 0x00010000];
    let little: Vec<u8> = words.iter().flat_map(|v| v.to_le_bytes()).collect();
    let from_memory = gfx_auxil::read_spirv(Cursor::new(little)).unwrap();
    let mut swapped = words.clone();
    swapped.swap(2, 3);
    observe!(1, from_memory, words.clone(), swapped);
    let big: Vec<u8> = words.iter().flat_map(|v| v.to_be_bytes()).collect();
    let from_stream = gfx_auxil::read_spirv(Pieces(Cursor::new(big))).unwrap();
    let short = words[..words.len() - 1].to_vec();
    observe!(2, from_stream, words, short);
}
