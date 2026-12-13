#![forbid(unsafe_code)]

use std::io::Cursor;

/// Build the 14-byte MS3D header: 10-byte magic + little-endian version 4.
/// `Model::from_reader` drives the pub(crate) `IoReader`, whose first
/// `read(14)` on 0.1.2 forms a slice over uninitialized Vec capacity.
fn header_bytes() -> Vec<u8> {
    let mut data = Vec::with_capacity(14);
    data.extend_from_slice(b"MS3D000000");
    data.extend_from_slice(&4i32.to_le_bytes());
    data
}

fn main() {
    let reader = Cursor::new(header_bytes());
    // On 0.1.2 Miri aborts here with uninitialized-memory UB before a Result
    // is produced. On 0.1.3 the buffer is resize-zeroed first, so the call
    // proceeds and returns a normal EOF error after the valid header.
    match ms3d::Model::from_reader(reader) {
        Ok(_) => println!("B206_READER_OK_UNEXPECTED"),
        Err(_) => println!("B206_READER_RETURNED_ERR_NO_UB"),
    }
}
