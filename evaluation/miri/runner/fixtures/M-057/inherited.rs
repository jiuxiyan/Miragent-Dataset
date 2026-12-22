#[test] fn repaired_entry_completes() { main(); }
#[test] fn one_item_sequence_is_exact() {
    let mut it=Box::new(CoroutineIteratorAdapter(firstn()));
    assert_eq!(it.next(),Some(0)); assert_eq!(it.next(),None);
}
#[test] fn independent_adapters_start_at_zero() {
    for _ in 0..4 { let mut it=Box::new(CoroutineIteratorAdapter(firstn())); assert_eq!(it.next(),Some(0)); assert_eq!(it.next(),None); }
}
