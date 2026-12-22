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

use tectonic_xdv::{FileType, XdvError, XdvEvents, XdvParser};
#[derive(Debug)]
struct Error;
impl From<XdvError> for Error {
    fn from(_: XdvError) -> Self {
        Error
    }
}
impl From<std::io::Error> for Error {
    fn from(_: std::io::Error) -> Self {
        Error
    }
}
#[derive(Default)]
struct Notes(Vec<Vec<u8>>);
impl XdvEvents for Notes {
    type Error = Error;
    fn handle_header(&mut self, _: FileType, c: &[u8]) -> Result<(), Error> {
        self.0.push(c.to_vec());
        Ok(())
    }
    fn handle_special(&mut self, c: &[u8]) -> Result<(), Error> {
        self.0.push(c.to_vec());
        Ok(())
    }
}
fn doc() -> Vec<u8> {
    let mut bytes = vec![247, 7];
    let mut units = vec![];
    for v in [25_400_000u32, 473_628_672, 1000] {
        units.extend_from_slice(&v.to_be_bytes());
    }
    bytes.extend_from_slice(&units);
    bytes.push(3);
    bytes.extend_from_slice(b"owl");
    let start = bytes.len() as u32;
    bytes.push(139);
    bytes.extend_from_slice(&[0u8; 40]);
    bytes.extend_from_slice(&(-1i32).to_be_bytes());
    bytes.extend_from_slice(&[239, 3, b'p', b'e', b'n', 140]);
    let post = bytes.len() as u32;
    bytes.push(248);
    bytes.extend_from_slice(&start.to_be_bytes());
    bytes.extend_from_slice(&units);
    bytes.extend_from_slice(&[0u8; 10]);
    bytes.extend_from_slice(&1u16.to_be_bytes());
    bytes.push(249);
    bytes.extend_from_slice(&post.to_be_bytes());
    bytes.extend_from_slice(&[7, 223, 223, 223, 223]);
    while bytes.len() % 4 != 0 {
        bytes.push(223)
    }
    bytes
}
struct Pages<'a>(&'a [u8]);
impl std::io::Read for Pages<'_> {
    fn read(&mut self, b: &mut [u8]) -> std::io::Result<usize> {
        let n = b.len().min(9);
        self.0.read(&mut b[..n])
    }
}
fn main() {
    let bytes = doc();
    let (all, x) = XdvParser::process(bytes.as_slice(), Notes::default()).unwrap();
    let expected = vec![b"owl".to_vec(), b"pen".to_vec()];
    observe!(1, all.0.clone(), expected.clone(), vec![b"pen".to_vec()]);
    let (parts, y) = XdvParser::process(Pages(&bytes), Notes::default()).unwrap();
    observe!(
        2,
        (parts.0, x == y),
        (expected, true),
        (vec![b"owl".to_vec()], false)
    );
}
