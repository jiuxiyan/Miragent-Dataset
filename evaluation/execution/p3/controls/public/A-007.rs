#![forbid(unsafe_code)]
use claxon::FlacReader;

fn main() {
    // A valid, silent 64-sample mono PCM block, encoded as FLAC.
    let silence: [u8; 54] = [
        0x66, 0x4c, 0x61, 0x43, 0x80, 0, 0, 0x22, 0, 0x40, 0, 0x40, 0, 0, 0, 0, 0, 0x95, 1, 0xf4,
        0, 0xf0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0xff, 0xf8, 0x64, 8,
        0, 0x3f, 0x5e, 0, 0, 0, 0xc6, 0x3c,
    ];
    let mut reader = FlacReader::new(&silence[..]).expect("valid stream");
    let info = reader.streaminfo();
    assert_eq!(
        (info.channels, info.bits_per_sample, info.sample_rate),
        (1, 16, 8000)
    );
    let mut blocks = reader.blocks();
    let block = blocks
        .read_next_or_eof(Vec::new())
        .expect("decode")
        .expect("first block");
    assert_eq!(block.channels(), 1);
    assert_eq!(block.duration(), 64);
    assert_eq!(block.channel(0), &[0; 64]);
    assert!(blocks.read_next_or_eof(Vec::new()).expect("end").is_none());
    println!("channels=1 samples=64 zeros=64 eof=true");
}
