#![forbid(unsafe_code)]
// Additional public control. Only borrowed literals, no external data.
use intaglio::SymbolTable;

fn main() {
    let words = ["red", "blue", "red", "山", "blue", "山", "green"];
    let expected_lengths = [1, 2, 2, 3, 3, 3, 4];
    let mut table = SymbolTable::new();
    let mut prior = Vec::new();
    for (i, &word) in words.iter().enumerate() {
        let symbol = table.intern(word).expect("intern literal");
        assert_eq!(table.len(), expected_lengths[i]);
        for (j, &previous) in prior.iter().enumerate() {
            assert_eq!(previous == symbol, words[j] == word);
            assert_eq!(table.get(previous), Some(words[j]));
        }
        assert_eq!(table.check_interned(word), Some(symbol));
        assert_eq!(table.get(symbol), Some(word));
        prior.push(symbol);
    }
    assert_eq!(table.check_interned("absent"), None);
    assert_eq!(table.len(), 4);
    println!("observations={} unique={}", prior.len(), table.len());
}
