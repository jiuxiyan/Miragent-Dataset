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

use xmas_elf::{sections::SectionData, ElfFile};
fn word(b: &mut [u8], at: usize, n: u32) {
    b[at..at + 4].copy_from_slice(&n.to_le_bytes());
}
#[repr(align(8))]
struct Bytes([u8; 300]);
fn main() {
    let mut storage = Bytes([0; 300]);
    let b = &mut storage.0[..];
    b[..7].copy_from_slice(&[0x7f, 69, 76, 70, 1, 1, 1]);
    b[16] = 1;
    b[18] = 3;
    b[20] = 1;
    b[32] = 52;
    b[40] = 52;
    b[46] = 40;
    b[48] = 4;
    for (ix, kind, offset, size, link, first, align, width) in [
        (1, 5, 212, 28, 2, 0, 4, 4),
        (2, 11, 240, 48, 3, 1, 4, 16),
        (3, 3, 288, 11, 0, 0, 1, 0),
    ] {
        let sh = 52 + 40 * ix;
        for (field, v) in [
            (4, kind),
            (16, offset),
            (20, size),
            (24, link),
            (28, first),
            (32, align),
            (36, width),
        ] {
            word(b, sh + field, v);
        }
    }
    for (j, value) in [2u32, 3, 1, 0, 0, 2, 0].iter().enumerate() {
        word(b, 212 + j * 4, *value);
    }
    word(b, 256, 1);
    b[268] = 16;
    word(b, 272, 6);
    b[284] = 16;
    b[288..299].copy_from_slice(b"\0sand\0mint\0");
    let file = ElfFile::new(b).unwrap();
    let h = file.section_header(1).unwrap();
    let table = match h.get_data(&file).unwrap() {
        SectionData::HashTable(hash) => hash,
        _ => panic!("section type"),
    };
    let raw = h.raw_data(&file);
    let mut links = vec![];
    for i in 0..3 {
        links.push(table.get_chain(i));
    }
    let buckets = (table.get_bucket(0), table.get_bucket(1));
    observe!(
        1,
        (raw.len(), links),
        (28, vec![0, 2, 0]),
        (28, vec![2, 0, 0])
    );
    observe!(2, buckets, (1, 0), (0, 1));
}
