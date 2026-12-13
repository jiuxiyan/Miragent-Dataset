#![forbid(unsafe_code)]
// Legal control (identical byte-for-byte on vulnerable and fixed arms).
// A well-formed encoded internal key (>= the 8-byte trailer) so every accessor stays in
// bounds; must exit rc0 with zero UB on both versions and both profiles.
use surrealkv::InternalKeyRef;

fn main() {
    // 4 user-key bytes + 8-byte trailer = 12 bytes, always >= 8.
    let encoded: Vec<u8> = vec![0x6b, 0x65, 0x79, 0x21, 0, 0, 0, 0, 0, 0, 0, 1];
    let r = InternalKeyRef::from_encoded(&encoded[..]);
    let user = r.user_key();
    let trailer = r.trailer();
    let seq = r.seq_num();
    assert_eq!(user, &[0x6b, 0x65, 0x79, 0x21], "user key round-trip mismatch");
    assert_eq!(encoded.len() - 8, 4);
    println!("legal key: user={}B trailer={trailer} seq={seq}", user.len());
}
