#[test] fn repaired_entry_completes() { main(); }
#[test] fn selects_only_the_second_field() {
    for pair in [(0,0),(-7,9),(i32::MIN,i32::MAX)] {
        let mut value=pair; assert_eq!(*foo(&mut value), pair.1);
        *foo(&mut value)=17; assert_eq!(value,(pair.0,17));
    }
}
#[test] fn repeated_borrows_remain_local() {
    let mut value=(4,5); for n in 0..8 { *foo(&mut value)=n; assert_eq!(value,(4,n)); }
}
