// Normal behaviour of string-interner's public interface that the fix has to keep.
use string_interner::{DefaultStringInterner, Sym};

#[test]
fn intern_resolve_get_agree() {
    let mut interner = DefaultStringInterner::new();
    assert!(interner.is_empty());
    let alpha = interner.get_or_intern("alpha");
    let beta = interner.get_or_intern("beta");
    assert_ne!(alpha, beta);
    assert_eq!(alpha, interner.get_or_intern("alpha"));
    assert_eq!(Some(alpha), interner.get("alpha"));
    assert_eq!(None, interner.get("gamma"));
    assert_eq!(Some("alpha"), interner.resolve(alpha));
    assert_eq!(Some("beta"), interner.resolve(beta));
    assert_eq!(2, interner.len());
    assert_eq!(2, interner.iter().count());
    assert_eq!(2, interner.iter_values().count());
}

#[test]
fn clone_keeps_symbols_and_both_interners_stay_usable() {
    let mut old = DefaultStringInterner::new();
    let words = ["alpha", "beta", "gamma"];
    let symbols: Vec<Sym> = words.iter().map(|word| old.get_or_intern(*word)).collect();
    let mut new = old.clone();
    for (word, symbol) in words.iter().zip(&symbols) {
        assert_eq!(Some(*symbol), new.get(*word));
        assert_eq!(Some(*word), new.resolve(*symbol));
        assert_eq!(*symbol, old.get_or_intern(*word));
    }
    let extra = new.get_or_intern("delta");
    assert_eq!(None, old.get("delta"));
    assert_eq!(Some("delta"), new.resolve(extra));
    assert_eq!(3, old.len());
    assert_eq!(4, new.len());
}

#[test]
fn collect_and_shrink_keep_lookups_and_order() {
    let mut interner: DefaultStringInterner = ["one", "two", "one", "three"].to_vec().into_iter().collect();
    assert_eq!(3, interner.len());
    interner.shrink_to_fit();
    assert_eq!(vec!["one", "two", "three"], interner.iter_values().collect::<Vec<&str>>());
    let two = interner.get("two").unwrap();
    assert_eq!(Some("two"), interner.resolve(two));
    assert_eq!(interner.len(), interner.iter().map(|(_, value)| value).collect::<Vec<&str>>().len());
}
