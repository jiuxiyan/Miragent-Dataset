#![forbid(unsafe_code)]
// B208 negative witness: first read returns a short, newline-free prefix (n < 4096).
// csv-sniffer 0.1.1 leaves bytes [n..4096] uninitialized and memchr reads them -> Miri UB abort.
// csv-sniffer 0.2.0 zero-initializes the buffer; memchr finds no newline, loops, and the second
// read returns a safe Err which propagates cleanly (exit 0, no UB).
use std::io::{self, Read, Seek, SeekFrom};

use csv_sniffer::metadata::{Comment, Dialect, Escape, Header, Quote};

struct FailReader {
    head: Vec<u8>,
    calls: usize,
    pos: u64,
}

impl Read for FailReader {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        if self.calls == 0 {
            self.calls += 1;
            let n = self.head.len().min(buf.len());
            buf[..n].copy_from_slice(&self.head[..n]);
            self.pos += n as u64;
            Ok(n)
        } else {
            Err(io::Error::new(
                io::ErrorKind::Other,
                "b208 forced second-read error",
            ))
        }
    }
}

impl Seek for FailReader {
    fn seek(&mut self, pos: SeekFrom) -> io::Result<u64> {
        match pos {
            SeekFrom::Start(p) => {
                self.pos = p;
                Ok(p)
            }
            _ => Err(io::Error::new(
                io::ErrorKind::Other,
                "b208 only supports SeekFrom::Start",
            )),
        }
    }
}

fn dialect() -> Dialect {
    Dialect {
        delimiter: b',',
        header: Header {
            has_header_row: true,
            num_preamble_rows: 1,
        },
        terminator: csv::Terminator::CRLF,
        quote: Quote::None,
        doublequote_escapes: true,
        escape: Escape::Disabled,
        comment: Comment::Disabled,
        flexible: false,
    }
}

fn main() {
    let reader = FailReader {
        head: b"abcdefghijklmnop".to_vec(),
        calls: 0,
        pos: 0,
    };
    match dialect().open_reader(reader) {
        Ok(_) => println!("UNEXPECTED OK: snip_preamble returned a reader"),
        Err(e) => println!("clean error return, no UB: {e}"),
    }
}
