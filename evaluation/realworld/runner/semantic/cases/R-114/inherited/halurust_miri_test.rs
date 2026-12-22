// CVE-2021-45694: Window can read out of bounds if Read returns more bytes than buffer size
// The Window struct uses reader.read() return value to set_len on a Vec,
// but doesn't verify the returned count is <= buffer capacity.
// A malicious Read impl could claim to have written more bytes than the buffer size.

extern crate rdiff;

use rdiff::BlockHashes;
use std::io::Cursor;

#[test]
fn test_window_normal_read() {
    let data = b"Hello, World! This is a test of the rdiff library.";
    let result = BlockHashes::new(Cursor::new(&data[..]), 8);
    assert!(result.is_ok());
}

#[test]
fn test_window_small_block_size() {
    let data = b"abcdefghijklmnopqrstuvwxyz";
    let result = BlockHashes::new(Cursor::new(&data[..]), 4);
    assert!(result.is_ok());
}

#[test]
fn test_window_empty_input() {
    let data: &[u8] = b"";
    let result = BlockHashes::new(Cursor::new(data), 8);
    assert!(result.is_ok());
}

#[test]
fn test_window_single_byte() {
    let data = b"x";
    let result = BlockHashes::new(Cursor::new(&data[..]), 8);
    assert!(result.is_ok());
}

#[test]
fn test_diff_and_update() {
    let data1 = b"The quick brown fox jumps over the lazy dog";
    let data2 = b"The quick brown cat jumps over the lazy dog";

    let mut hashes = BlockHashes::new(Cursor::new(&data1[..]), 8).unwrap();
    let diff = hashes.diff_and_update(Cursor::new(&data2[..]));
    assert!(diff.is_ok());
}

#[test]
fn test_diff_identical() {
    let data = b"identical content here";
    let mut hashes = BlockHashes::new(Cursor::new(&data[..]), 8).unwrap();
    let diff = hashes.diff_and_update(Cursor::new(&data[..])).unwrap();
    assert!(diff.is_empty());
}

#[test]
fn test_block_size_larger_than_input() {
    let data = b"short";
    let result = BlockHashes::new(Cursor::new(&data[..]), 1024);
    assert!(result.is_ok());
}
