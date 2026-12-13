#![forbid(unsafe_code)]
// Sound legal control (byte-identical on vulnerable and fixed arms).
// A literal frame [ctrl=2 -> 3 bytes] decompressed into an output buffer that is too small (1).
// Both versions run the `out_len + ctrl > out_len_should` check and return BufferTooSmall BEFORE
// any unsafe pointer write; the uninitialized set_len (0.3.1) is never read as a scalar and u8 has
// no validating Drop glue, so this early-return path is rc0 with zero UB on both versions and both
// profiles. It proves the harness drives the real public API and only diverges where the defects are.
use lzf::decompress;
use lzf::LzfError;

fn main() {
    let frame = [2u8, b'A', b'B', b'C'];
    match decompress(&frame[..], 1) {
        Err(LzfError::BufferTooSmall) => println!("legal_control: BufferTooSmall returned before any unsafe write"),
        other => panic!("expected BufferTooSmall, got {other:?}"),
    }
}
