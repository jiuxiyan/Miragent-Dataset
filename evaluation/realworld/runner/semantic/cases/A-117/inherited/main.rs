#![forbid(unsafe_code)]
use obstack::Obstack;
fn main() {
    let storage = Obstack::new();
    let mut cells: Vec<_> = (1u32..=8).map(|k| storage.push_copy(k * 12)).collect();
    let mut expected: Vec<_> = (1u32..=8).map(|i| i * 12).collect();
    for (i, x) in [(3, 44), (0, 30), (2, 22), (5, 81), (3, 30)] {
        *cells[i] = x;
        expected[i] = x;
        for (actual, want) in cells.iter().zip(&expected) {
            assert_eq!(**actual, *want);
        }
    }
    println!("pass debug={}", cfg!(debug_assertions));
}
