//! L-007 · libflate 0.1.24 · functional tests of `MultiDecoder` across members
//!
//! A stream of several members, the reader returned when the stream ends, the end of the stream
//! reported again, and bytes that are not a GZIP stream following a member. These pass on the
//! original and on the fixed release alike natively: they are the interface the fix has to keep.
//! Under Miri the original reports undefined behaviour at every member boundary (the operation
//! the advisory is about), so this file is registered with its native configurations only.

use libflate::gzip::MultiDecoder;
use std::io::Read;

/// A member with no content and the given modification time.
fn empty_member(modification_time: u32) -> Vec<u8> {
    let mut member = vec![0x1f, 0x8b, 8, 0, 0, 0, 0, 0, 0, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0];
    member[4..8].copy_from_slice(&modification_time.to_le_bytes());
    member
}

#[test]
fn multi_decoder_reads_a_stream_of_members_without_content() {
    let mut stream = empty_member(1);
    stream.extend(empty_member(2));
    stream.extend(empty_member(3));
    let mut decoder = MultiDecoder::new(&stream[..]).unwrap();
    let mut buf = Vec::new();
    decoder.read_to_end(&mut buf).unwrap();
    assert!(buf.is_empty());
    // the decoder reports the header of the last member of the stream
    assert_eq!(decoder.header().modification_time(), 3);
}

#[test]
fn multi_decoder_returns_the_reader_when_the_stream_ends() {
    let stream = empty_member(7);
    let mut decoder = MultiDecoder::new(&stream[..]).unwrap();
    let mut buf = [0u8; 8];
    assert_eq!(decoder.read(&mut buf).unwrap(), 0);
    assert_eq!(decoder.read(&mut buf).unwrap(), 0);
    assert_eq!(decoder.as_inner_ref().len(), 0);
    assert_eq!(decoder.into_inner(), &[][..]);
}

#[test]
fn multi_decoder_rejects_what_follows_a_member_when_it_is_not_a_gzip_stream() {
    let mut stream = empty_member(0);
    stream.extend(b"not a member");
    let mut decoder = MultiDecoder::new(&stream[..]).unwrap();
    let mut buf = [0u8; 8];
    let err = decoder.read(&mut buf).unwrap_err();
    assert_eq!(err.to_string(), "Unexpected GZIP ID: value=[110, 111], expected=[31, 139]");
}
