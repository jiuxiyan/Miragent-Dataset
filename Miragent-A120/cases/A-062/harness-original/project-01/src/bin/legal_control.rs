#![forbid(unsafe_code)]
// Legal control: intern borrowed `'static` contents, whose `Interned` variant stays
// `Static`. No owned buffer is ever moved, so no move-retag can pop the map key's
// borrow. This bin must stay clean on both versions and both profiles; it only proves
// that the harness, the toolchain and the pinned crate build are sane.
use intaglio::SymbolTable;

fn main() {
    let mut table = SymbolTable::new();
    let first = table.intern("abc").expect("intern abc");
    let second = table.intern("xyz").expect("intern xyz");
    assert_eq!(table.get(first), Some("abc"));
    assert_eq!(table.get(second), Some("xyz"));
    assert_eq!(table.check_interned("abc"), Some(first));
    assert_eq!(table.len(), 2);
    println!(
        "intaglio control clean: len={} first={} second={}",
        table.len(),
        table.get(first).unwrap(),
        table.get(second).unwrap()
    );
}
