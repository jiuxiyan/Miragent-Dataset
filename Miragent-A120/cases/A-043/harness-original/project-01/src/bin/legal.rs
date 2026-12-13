#![forbid(unsafe_code)]

/// Legal control through the safe `SliceReader` entry point (`Model::from_bytes`),
/// which never touches the vulnerable `IoReader`. Must stay clean on both endpoints.
fn header_bytes() -> Vec<u8> {
    let mut data = Vec::with_capacity(14);
    data.extend_from_slice(b"MS3D000000");
    data.extend_from_slice(&4i32.to_le_bytes());
    data
}

fn main() {
    let data = header_bytes();
    match ms3d::Model::from_bytes(&data) {
        Ok(_) => println!("B206_BYTES_OK_UNEXPECTED"),
        Err(_) => println!("B206_BYTES_RETURNED_ERR_CLEAN"),
    }
}
