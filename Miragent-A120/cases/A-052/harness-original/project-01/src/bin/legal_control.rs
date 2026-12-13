//! Legal 3x3 transpose: must run clean under Miri on both versions.
#![forbid(unsafe_code)]

use transpose::transpose;

fn main() {
    let input: Vec<u64> = (0..9u64).collect();
    let mut output = vec![0u64; 9];
    transpose(&input, &mut output, 3, 3);
    assert_eq!(output, vec![0, 3, 6, 1, 4, 7, 2, 5, 8]);
}
