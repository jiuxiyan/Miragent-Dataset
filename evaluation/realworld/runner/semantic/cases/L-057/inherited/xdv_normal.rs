//! L-057 · tectonic_xdv 0.1.11 · functional tests of `XdvParser::process` with ordinary readers
//!
//! One document read in one piece, the same document with the read split at every byte, a
//! `\special` longer than the parser's buffer, a document that ends early, and a preamble with an
//! unknown identifier. These pass on the original and on the fixed release alike: the events, the
//! byte count and the error cases are the interface the fix has to keep.
//!
//! Every reader here fills the buffer it is given. A reader that hands out less than one
//! instruction per call makes both releases double their buffer on every call; that is a defect of
//! both releases which the advisory is not about, and no test here depends on it.

use std::error::Error;
use std::fmt::{self, Display, Formatter};
use std::io::{self, Cursor, Read};
use tectonic_xdv::{FileType, XdvError, XdvEvents, XdvParser};

fn u32be(out: &mut Vec<u8>, v: u32) {
    out.extend_from_slice(&v.to_be_bytes());
}

/// A one-page XDV document: the preamble with a comment, one page whose text is "Hi" set with the
/// compact character opcodes and one `\special`, the end of the page, the postamble and the
/// post-postamble.
fn document_with_special(special: &[u8]) -> Vec<u8> {
    let comment = b"tectonic_xdv 0.1.11";
    let mut d = vec![247, 7];
    u32be(&mut d, 25_400_000);
    u32be(&mut d, 473_628_672);
    u32be(&mut d, 1000);
    d.push(comment.len() as u8);
    d.extend_from_slice(comment);
    d.push(139);
    for counter in &[0, 1, 0, 0, 0, 0, 0, 0, 0, 0] {
        u32be(&mut d, *counter);
    }
    u32be(&mut d, -1i32 as u32);
    d.extend_from_slice(&[72, 105]);
    let n = special.len();
    match n {
        0..=239 => d.extend_from_slice(&[239, n as u8]), // special with a one-byte length
        _ => {
            d.push(240); // special with a two-byte length
            d.extend_from_slice(&(n as u16).to_be_bytes());
        }
    }
    d.extend_from_slice(special);
    d.push(140);
    let postamble = d.len() as u32;
    d.push(248);
    u32be(&mut d, 0);
    u32be(&mut d, 25_400_000);
    u32be(&mut d, 473_628_672);
    u32be(&mut d, 1000);
    u32be(&mut d, 0);
    u32be(&mut d, 0);
    d.extend_from_slice(&[0, 1]);
    d.extend_from_slice(&[0, 1]);
    d.push(249);
    u32be(&mut d, postamble);
    d.push(7);
    u32be(&mut d, 0xDFDF_DFDF);
    d
}

fn document() -> Vec<u8> {
    document_with_special(b"color=1")
}

/// Delivers the first `split` bytes on the first call and the rest on the second, as a socket does
/// that hands out one packet and then the remainder; afterwards it reports the end of the stream.
struct TwoReads<'a> {
    data: &'a [u8],
    pos: usize,
    first: usize,
}

impl Read for TwoReads<'_> {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        let end = if self.pos < self.first { self.first } else { self.data.len() };
        let n = (end - self.pos).min(buf.len());
        buf[..n].copy_from_slice(&self.data[self.pos..self.pos + n]);
        self.pos += n;
        Ok(n)
    }
}

#[derive(Debug, Default)]
struct Recorder {
    filetype: Option<FileType>,
    comment: Vec<u8>,
    pages: Vec<[i32; 10]>,
    chars: Vec<Vec<i32>>,
    specials: Vec<Vec<u8>>,
}

/// The error type the events carry (as the crate's own example defines one).
#[derive(Debug)]
enum EventError {
    Xdv(XdvError),
    Io(io::Error),
}

impl Display for EventError {
    fn fmt(&self, f: &mut Formatter) -> fmt::Result {
        match self {
            EventError::Xdv(e) => write!(f, "{}", e),
            EventError::Io(e) => write!(f, "{}", e),
        }
    }
}

impl Error for EventError {}

impl From<XdvError> for EventError {
    fn from(e: XdvError) -> Self {
        EventError::Xdv(e)
    }
}

impl From<io::Error> for EventError {
    fn from(e: io::Error) -> Self {
        EventError::Io(e)
    }
}

impl XdvEvents for Recorder {
    type Error = EventError;

    fn handle_header(&mut self, filetype: FileType, comment: &[u8]) -> Result<(), EventError> {
        self.filetype = Some(filetype);
        self.comment = comment.to_vec();
        Ok(())
    }

    fn handle_begin_page(&mut self, counters: &[i32], _previous_bop: i32) -> Result<(), EventError> {
        let mut c = [0i32; 10];
        c.copy_from_slice(counters);
        self.pages.push(c);
        Ok(())
    }

    fn handle_char_run(&mut self, chars: &[i32]) -> Result<(), EventError> {
        self.chars.push(chars.to_vec());
        Ok(())
    }

    fn handle_special(&mut self, contents: &[u8]) -> Result<(), EventError> {
        self.specials.push(contents.to_vec());
        Ok(())
    }
}

fn check_events(events: &Recorder) {
    assert_eq!(events.filetype, Some(FileType::Xdv));
    assert_eq!(events.comment, b"tectonic_xdv 0.1.11");
    assert_eq!(events.pages, vec![[0, 1, 0, 0, 0, 0, 0, 0, 0, 0]]);
    assert_eq!(events.chars, vec![vec![72, 105]]);
    assert_eq!(events.specials, vec![b"color=1".to_vec()]);
}

#[test]
fn xdv_whole_document() {
    let d = document();
    let (events, n_bytes) = XdvParser::process(Cursor::new(&d), Recorder::default()).expect("a complete document");
    assert_eq!(n_bytes, d.len() as u64);
    check_events(&events);
}

#[test]
fn xdv_read_split_inside_an_instruction() {
    // at every byte of the document, the instruction under the split waits for the next read
    // (a first read of zero bytes would be the end of the stream, as `Read` defines it)
    let d = document();
    for split in 1..d.len() {
        let (events, n_bytes) =
            XdvParser::process(TwoReads { data: &d, pos: 0, first: split }, Recorder::default()).expect("a complete document");
        assert_eq!(n_bytes, d.len() as u64);
        check_events(&events);
    }
}

#[test]
fn xdv_special_longer_than_the_buffer() {
    // the parser's first buffer is 4096 bytes; the special spans beyond it
    let d = document_with_special(&vec![b'x'; 5000]);
    let (events, n_bytes) = XdvParser::process(Cursor::new(&d), Recorder::default()).expect("a complete document");
    assert_eq!(n_bytes, d.len() as u64);
    assert_eq!(events.pages.len(), 1);
    assert_eq!(events.chars, vec![vec![72, 105]]);
    assert_eq!(events.specials, vec![vec![b'x'; 5000]]);
}

#[test]
fn xdv_document_ends_early() {
    let d = document();
    let cut = &d[..d.len() - 1];
    let outcome = XdvParser::process(Cursor::new(cut), Recorder::default());
    assert!(matches!(outcome, Err(EventError::Xdv(XdvError::UnexpectedEndOfStream))));
}

#[test]
fn xdv_unknown_identifier() {
    let mut d = document();
    d[1] = 8; // neither the XDV nor the SPX identifier
    let outcome = XdvParser::process(Cursor::new(&d), Recorder::default());
    assert!(matches!(outcome, Err(EventError::Xdv(XdvError::Malformed(2)))));
}
