// CVE-2021-45689: Reading on uninitialized buffer in gfx_auxil::read_spirv()
// The function uses Vec::with_capacity + set_len without initialization,
// then passes the uninitialized buffer to read_exact via raw pointer cast.
// Miri should detect reads of uninitialized memory.

use std::io::Cursor;

#[test]
fn test_read_spirv_valid() {
    // Minimal valid SPIR-V: magic 0x07230203
    let spirv_data: Vec<u8> = vec![
        0x03, 0x02, 0x23, 0x07, // magic (little-endian)
        0x00, 0x00, 0x01, 0x00, // version
        0x00, 0x00, 0x00, 0x00, // generator
        0x01, 0x00, 0x00, 0x00, // bound
        0x00, 0x00, 0x00, 0x00, // reserved
    ];
    let cursor = Cursor::new(spirv_data);
    let result = gfx_auxil::read_spirv(cursor);
    assert!(result.is_ok());
    let words = result.unwrap();
    assert_eq!(words[0], 0x07230203);
}

#[test]
fn test_read_spirv_big_endian() {
    let spirv_data: Vec<u8> = vec![
        0x07, 0x23, 0x02, 0x03, // magic (big-endian, needs swap)
        0x00, 0x01, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x01,
        0x00, 0x00, 0x00, 0x00,
    ];
    let cursor = Cursor::new(spirv_data);
    let result = gfx_auxil::read_spirv(cursor);
    assert!(result.is_ok());
}

#[test]
fn test_read_spirv_not_aligned() {
    // Size not divisible by 4
    let data = vec![0x03, 0x02, 0x23, 0x07, 0x00];
    let cursor = Cursor::new(data);
    let result = gfx_auxil::read_spirv(cursor);
    assert!(result.is_err());
}

#[test]
fn test_read_spirv_empty() {
    let data: Vec<u8> = vec![];
    let cursor = Cursor::new(data);
    let result = gfx_auxil::read_spirv(cursor);
    assert!(result.is_err());
}

#[test]
fn test_read_spirv_bad_magic() {
    let data: Vec<u8> = vec![
        0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x01, 0x00,
        0x00, 0x00, 0x00, 0x00,
        0x01, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00,
    ];
    let cursor = Cursor::new(data);
    let result = gfx_auxil::read_spirv(cursor);
    assert!(result.is_err());
}
