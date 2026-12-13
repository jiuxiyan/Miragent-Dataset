#![forbid(unsafe_code)]
// Manifestation 2: the same stale key read, reached through `intern`'s own
// early-return branch when identical owned contents are interned a second time.
use intaglio::SymbolTable;

fn main() {
    let mut table = SymbolTable::new();
    let first = table.intern("abc".to_string()).expect("intern abc");
    let again = table.intern("abc".to_string()).expect("intern abc again");
    println!(
        "intaglio re-intern returned first={:?} again={:?} equal={}",
        first,
        again,
        first == again
    );
}
