#![forbid(unsafe_code)]

use std::io::{self, Read};

/// Fully initializes every destination byte before marc parses it. The leader
/// claims length 24; body bytes 7..12 encode data_offset 24, yielding an empty
/// but syntactically valid directory. This control never observes uninitialized
/// memory on either endpoint.
struct LegalReader {
    chunks: Vec<Vec<u8>>,
}

impl Read for LegalReader {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        if self.chunks.is_empty() {
            return Ok(0);
        }
        let mut chunk = self.chunks.remove(0);
        let n = chunk.len().min(buf.len());
        for slot in buf.iter_mut().take(n) {
            *slot = chunk.remove(0);
        }
        if !chunk.is_empty() {
            self.chunks.insert(0, chunk);
        }
        Ok(n)
    }
}

fn main() {
    let mut body = vec![b'0'; 19];
    // Overall record indices 12..17 correspond to body indices 7..12.
    body[7..12].copy_from_slice(b"00024");
    let mut reader = LegalReader {
        chunks: vec![b"00024".to_vec(), body],
    };
    match marc::Record::read(&mut reader) {
        Ok(_) => println!("B209_LEGAL_RECORD_OK_NO_UB"),
        Err(err) => {
            println!("B209_LEGAL_UNEXPECTED_ERR: {err}");
        }
    }
}
