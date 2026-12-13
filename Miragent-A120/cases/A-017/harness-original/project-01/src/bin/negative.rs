#![forbid(unsafe_code)]

use std::io::{self, Read};

/// Supplies a valid five-byte leader claiming total length 10, then observes the
/// destination byte before writing. On 1.5.0 that byte is uninitialized because
/// Record::read calls set_len before read_exact; on 2.0.0 resize zero-fills it.
struct ProbeReader {
    leader: Vec<u8>,
    body_seen: bool,
}

impl Read for ProbeReader {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        if !self.leader.is_empty() {
            let n = self.leader.len().min(buf.len());
            buf[..n].copy_from_slice(&self.leader.drain(..n).collect::<Vec<u8>>());
            return Ok(n);
        }
        if !self.body_seen {
            self.body_seen = true;
            // A safe Read implementation is allowed to inspect an initialized
            // buffer. This reads an invalid uninitialized byte on 1.5.0.
            let observed = buf[0];
            if observed == 0 {
                return Ok(0);
            }
        }
        Ok(0)
    }
}

fn main() {
    let mut reader = ProbeReader {
        leader: b"00010".to_vec(),
        body_seen: false,
    };
    match marc::Record::read(&mut reader) {
        Ok(_) => println!("B209_UNEXPECTED_RECORD_OK"),
        Err(_) => println!("B209_READER_RETURNED_ERR_NO_UB"),
    }
}
