#![deny(unsafe_code)]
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
use std::io::{Error, ErrorKind, Read, Result};
use std::{cell::Cell, rc::Rc};
struct Pages(Rc<Cell<usize>>);
impl Read for Pages {
    fn read(&mut self, dst: &mut [u8]) -> Result<usize> {
        if dst.is_empty() {
            return Ok(0);
        }
        if self.0.get() != 0 {
            return Err(Error::from(ErrorKind::WouldBlock));
        }
        for (index, x) in dst.iter_mut().enumerate() {
            *x = b"pearl"[index % 5];
        }
        self.0.set(dst.len());
        Ok(dst.len())
    }
}
fn main() {
    let count = Rc::new(Cell::new(0));
    let mut input = Reader::new(Pages(count.clone()));
    let baseline = input.slice(0..5).unwrap().to_vec();
    let temporary = input.get(count.get()).err().map(|e| e.kind());
    let valid = input.slice(1..4).unwrap().to_vec();
    observe!(
        1,
        (baseline, temporary, valid),
        (
            b"pearl".to_vec(),
            Some(ErrorKind::WouldBlock),
            b"ear".to_vec()
        ),
        (
            b"pearl".to_vec(),
            Some(ErrorKind::WouldBlock),
            b"rea".to_vec()
        )
    );
}
