#![forbid(unsafe_code)]
// RUSTSEC-2022-0067 uninitialized-memory probe (byte-identical source on both arms; only the lzf
// crate differs). The vulnerable 0.3.1 builds its hash table as
// `mem::uninitialized::<[usize; 1<<16]>()` and on the first loop iteration copies an
// uninitialized slot into the usize `ref_offset` (compress.rs:77). Producing that integer value
// from uninitialized bytes is UB Miri reports as "encountered uninitialized memory, but expected
// an integer" (rc1), independent of the later logical guards. The fixed 0.3.2 zero-initializes the
// table with vec![0; 1<<HLOG], so the same compression completes cleanly (rc0; Ok or a benign
// NoCompressionPossible, neither is UB).
use lzf::compress;

fn main() {
    let input = b"lzf-uninitialized-hash-table-probe-aaaaaaaaaaaaaaaaaaaaaaaaaaaa";
    match compress(&input[..]) {
        Ok(c) => println!("uninit_compress: compressed {} -> {} bytes", input.len(), c.len()),
        Err(e) => println!("uninit_compress: benign error (no UB): {e:?}"),
    }
}
