#![forbid(unsafe_code)]
// Corroboration arm: intern owned contents and never look the entry up by key. The
// only remaining key read is the crate's own `debug_assert_eq!` inside `intern`, so
// this bin isolates how far the defect reaches inside the crate: a build that keeps
// debug assertions trips on the crate's own invariant, an optimised build that strips
// them returns normally.
use intaglio::SymbolTable;

fn main() {
    let mut table = SymbolTable::new();
    let id = table.intern("abc".to_string()).expect("intern abc");
    println!(
        "intaglio owned intern completed: len={} id={:?} entry={:?}",
        table.len(),
        id,
        table.get(id)
    );
}
