//! Bin entry point; logic lives in the safe `clx_probe` library.

#![forbid(unsafe_code)]

fn main() {
    clx_probe::run_self_checks();

    // Legal control: block size 4 is an exact multiple of 2^1, so both Rice
    // partitions together overwrite every sample slot. Both claxon versions
    // must decode cleanly (Miri rc0) with four initialized zero samples.
    let block = clx_probe::decode_one(4)
        .expect("legal frame must decode")
        .expect("one block must be present");
    assert_eq!(block.channels(), 1);
    assert_eq!(block.duration(), 4);
    let ch = block.channel(0);
    assert_eq!(ch.len(), 4);
    for (i, &s) in ch.iter().enumerate() {
        assert_eq!(s, 0, "sample {} must decode to zero", i);
    }
    println!("legal control ok: {} clean initialized zero samples", ch.len());
}
