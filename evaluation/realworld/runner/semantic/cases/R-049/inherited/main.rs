#![forbid(unsafe_code)]
use intaglio::SymbolTable;

fn main() {
    let mut table = SymbolTable::with_capacity(12);
    assert!(table.is_empty());
    assert_eq!(table.iter().count(), 0);
    let tokens = ["alder", "sea glass", "cedar", "harbor", "delta"];
    let mut records = Vec::new();
    for word in tokens {
        let id = table.intern(word).expect("ordinary token");
        records.push((id, word));
    }
    assert!(!table.is_empty());
    let mut observed: Vec<_> = table.iter().collect();
    let mut symbols: Vec<_> = table.all_symbols().collect();
    let mut words: Vec<_> = table.strings().collect();
    for &(id, word) in &records {
        assert!(table.contains(id));
        assert_eq!(observed.iter().filter(|&&(s,w)| s==id && w==word).count(),1);
    }
    // Do not require allocator-specific capacities or an internal iteration order.
    observed.sort_by_key(|pair| pair.0.id());
    records.sort_by_key(|pair| pair.0.id());
    symbols.sort_by_key(|id| id.id());
    words.sort_unstable();
    let mut expected_words = tokens;
    expected_words.sort_unstable();
    assert_eq!(observed, records);
    assert_eq!(symbols, records.iter().map(|p| p.0).collect::<Vec<_>>());
    assert_eq!(words, expected_words);
    let mut iterator = table.iter();
    for _ in &records { assert!(iterator.next().is_some()); }
    assert!(iterator.next().is_none());
    println!("complete");
}
