//! L-007 · libflate 0.1.24 · functional tests of `MultiDecoder` that stay inside a member
//!
//! The header of the member being reported, the inner reader, a trailer with a wrong checksum, a
//! stream that ends inside the member, and input that is not a GZIP stream. These pass on the
//! original and on the fixed release alike: they are the interface the fix has to keep. Reading
//! past the end of a member is the operation the advisory is about; `l007_members` covers it.

use libflate::gzip::{CompressionLevel, MultiDecoder, Os};
use std::io::Cursor;
use std::io::Read;

/// A member with no content and the given modification time.
fn empty_member(modification_time: u32) -> Vec<u8> {
    let mut member = vec![0x1f, 0x8b, 8, 0, 0, 0, 0, 0, 0, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0];
    member[4..8].copy_from_slice(&modification_time.to_le_bytes());
    member
}

#[test]
fn multi_decoder_reports_the_header_of_the_member_it_reads() {
    let stream = empty_member(0x5A4B_CFE3);
    let mut decoder = MultiDecoder::new(&stream[..]).unwrap();
    assert_eq!(decoder.header().modification_time(), 0x5A4BCFE3);
    assert_eq!(decoder.header().os(), Os::Unix);
    assert_eq!(decoder.header().compression_level(), CompressionLevel::Unknown);
    // the reader is the stream after the ten bytes of its header
    assert!(*decoder.as_inner_ref() == &stream[10..]);
    assert!(*decoder.as_inner_mut() == &stream[10..]);
}

#[test]
fn multi_decoder_rejects_a_trailer_with_a_wrong_checksum() {
    let mut stream = empty_member(0);
    stream[12] = 1; // the checksum is the first field of the trailer; the checksum of no content is 0
    let mut decoder = MultiDecoder::new(Cursor::new(stream)).unwrap();
    let mut buf = [0u8; 8];
    let err = decoder.read(&mut buf).unwrap_err();
    assert_eq!(err.to_string(), "CRC32 mismatched: value=0, expected=1");
}

#[test]
fn multi_decoder_rejects_a_stream_that_ends_inside_the_member() {
    let stream = empty_member(0);
    let mut decoder = MultiDecoder::new(&stream[..13]).unwrap();
    let mut buf = [0u8; 8];
    let err = decoder.read(&mut buf).unwrap_err();
    assert_eq!(err.kind(), std::io::ErrorKind::UnexpectedEof);
}

#[test]
fn multi_decoder_rejects_input_that_is_not_a_gzip_stream() {
    let err = MultiDecoder::new(&b"nope"[..]).unwrap_err();
    assert_eq!(err.to_string(), "Unexpected GZIP ID: value=[110, 111], expected=[31, 139]");
    assert!(MultiDecoder::new(&[][..]).is_err());
}

#[test]
fn multi_decoder_unwraps_into_the_reader_it_was_given() {
    let stream = empty_member(0);
    let mut decoder = MultiDecoder::new(Cursor::new(stream.clone())).unwrap();
    decoder.as_inner_mut().set_position(4);
    let reader = decoder.into_inner();
    assert_eq!(reader.position(), 4);
    assert_eq!(reader.into_inner(), stream);
}
