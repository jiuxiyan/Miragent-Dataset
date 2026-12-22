#[test] fn repaired_entry_completes() { main(); }
#[test] fn writes_zero_and_returns_thirteen() {
    for initial in [i32::MIN,-1,0,42,i32::MAX] { let mut value=initial; assert_eq!(myfun(&mut value),13); assert_eq!(value,0); }
}
#[test] fn repeated_calls_are_idempotent() {
    let mut value=77; for _ in 0..8 { assert_eq!(myfun(&mut value),13); assert_eq!(value,0); }
}
