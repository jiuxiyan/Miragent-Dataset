#![forbid(unsafe_code)]
// B248 r15 bra RUSTSEC-2021-0008 soundness arm (byte-identical on both arms).
// A safe Read impl that always returns Err forces fill_buf to hand the source the
// buffer's full capacity. On bra 0.1.0 fill_buf grows the Vec with set_len(capacity)
// and, on Err, returns without truncating, leaving len == capacity with unwritten
// bytes; the second get(0) then reads an uninitialized heap byte -> Miri UB (rc1).
// On bra 0.1.1 fill_buf zero-fills via resize(capacity, 0) first, so the same
// program stays clean (rc0) and the second get returns Ok(0).
use bra_probe::Reader;
use std::io::{Error, ErrorKind, Read, Result as IoResult};

struct Failing;
impl Read for Failing {
    fn read(&mut self, _b: &mut [u8]) -> IoResult<usize> {
        Err(Error::new(ErrorKind::Other, "boom"))
    }
}

fn main() {
    let mut r = Reader::with_capacity(Failing, 8);
    let first = r.get(0);
    println!("first get is_err = {}", first.is_err());
    let second = r.get(0);
    println!("second get = {:?}", second);
}
