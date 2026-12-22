#[test] fn repaired_entry_completes() { main(); }
#[test] fn writes_and_returns_five() {
    for initial in [i32::MIN, -1, 0, 9, i32::MAX] {
        let mut value = initial;
        assert_eq!(foo(&mut value), 5);
        assert_eq!(value, 5);
    }
}
#[test] fn repeated_calls_are_stable() {
    let mut value = 99;
    for _ in 0..6 { assert_eq!(foo(&mut value), 5); assert_eq!(value, 5); }
}
