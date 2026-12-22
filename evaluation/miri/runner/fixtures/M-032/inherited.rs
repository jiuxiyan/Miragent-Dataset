#[test] fn repaired_entry_completes() { main(); }
#[test] fn stores_and_returns_five() {
    for initial in [i32::MIN, -10, 0, 42, i32::MAX] {
        let mut value = initial;
        assert_eq!(demo_mut_advanced_unique(&mut value), 5);
        assert_eq!(value, 5);
    }
}
#[test] fn repeated_calls_do_not_use_a_stale_leak() {
    let mut value = 1;
    for _ in 0..6 { assert_eq!(demo_mut_advanced_unique(&mut value), 5); assert_eq!(value, 5); }
}
