#![forbid(unsafe_code)]
// Manifestation 1 (user-visible): intern owned contents, then look the entry up by
// contents. `intern` stores a map key that points into the owned buffer and only
// afterwards moves that buffer into the entry vector; the move re-tags the allocation
// and pops the key's borrow, so reading the key afterwards is undefined.
use intaglio::SymbolTable;

fn main() {
    let mut table = SymbolTable::new();
    let id = table.intern("abc".to_string()).expect("intern abc");
    let hit = table.check_interned("abc");
    println!("intaglio post-intern lookup returned {:?} for {:?}", hit, id);
}
