#[test] fn repaired_entry_completes() { main(); }
#[test] fn tuple_wraps_the_second_field() {
    for pair in [(0,0),(-7,9),(i32::MIN,i32::MAX)] {
        let mut value=pair; let (r,)=foo(&mut value); assert_eq!(*r,pair.1); *r=23;
        assert_eq!(value,(pair.0,23));
    }
}
#[test] fn repeated_calls_preserve_first() {
    let mut value=(8,1); for n in -3..4 { let (r,)=foo(&mut value); *r=n; assert_eq!(value,(8,n)); }
}
