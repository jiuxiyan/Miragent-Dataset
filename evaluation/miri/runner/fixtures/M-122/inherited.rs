#[test] fn repaired_entry_completes() { main(); }
#[test] fn returns_thirteen_without_writing() {
    for initial in [i32::MIN,-1,0,42,i32::MAX] { let mut value=initial; assert_eq!(myfun(&mut value),13); assert_eq!(value,initial); }
}
#[test] fn repeated_reads_are_stable() {
    let mut value=77; for _ in 0..8 { assert_eq!(myfun(&mut value),13); assert_eq!(value,77); }
}
