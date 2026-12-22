#![forbid(unsafe_code)]
// Evaluator-owned normal client. Controlled substitutions act only on returned data.
fn inspect<T: std::cmp::PartialEq + std::fmt::Debug>(n: u32, got: T, want: T, alternative: T) {
    let inject = std::env::args().nth(1).and_then(|x| x.parse::<u32>().ok()) == Some(n);
    let seen = if inject { alternative } else { got };
    if seen != want {
        eprintln!("mismatch\t{}\t{:?}", n, seen);
        std::process::exit(71);
    }
    println!("ok\t{}\t{:?}", n, seen);
}
macro_rules! observe {
    ($number:expr, $measured:expr, $reference:expr, $contrast:expr $(,)?) => {
        inspect($number, $measured, $reference, $contrast)
    };
}

fn crc8(buf: &[u8]) -> u8 {
    let mut x = 0u8;
    for b in buf {
        x ^= b;
        for _ in 0..8 {
            x = if x & 128 != 0 { (x << 1) ^ 7 } else { x << 1 };
        }
    }
    x
}
fn crc16(buf: &[u8]) -> u16 {
    let mut x = 0u16;
    for b in buf {
        x ^= (*b as u16) << 8;
        for _ in 0..8 {
            x = if x & 0x8000 != 0 {
                (x << 1) ^ 0x8005
            } else {
                x << 1
            };
        }
    }
    x
}
fn main() {
    let mut d = b"fLaC".to_vec();
    d.extend_from_slice(&[128, 0, 0, 34, 0, 16, 0, 16, 0, 0, 0, 0, 0, 0]);
    d.extend_from_slice(&((8000u64 << 44) | (15u64 << 36) | 16).to_be_bytes());
    d.extend_from_slice(&[0u8; 16]);
    let mut frame = vec![255, 248, 100, 8, 0, 15];
    frame.push(crc8(&frame));
    frame.extend_from_slice(&[0, 0, 0]);
    let crc = crc16(&frame);
    frame.extend_from_slice(&crc.to_be_bytes());
    d.extend(frame);
    let mut r = claxon::FlacReader::new(&d[..]).unwrap();
    let meta = r.streaminfo();
    let samples = r.samples().collect::<Result<Vec<_>, _>>().unwrap();
    observe!(
        1,
        (meta.channels, meta.sample_rate, samples),
        (1, 8000, vec![0; 16]),
        (1, 8000, vec![0; 15])
    );
}
