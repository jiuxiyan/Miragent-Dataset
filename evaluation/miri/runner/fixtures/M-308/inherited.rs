#[test] fn repaired_entry_completes() { main(); }
#[test] fn selects_second_field() {
    for pair in [(0,0),(-7,9),(i32::MIN,i32::MAX)] {
        let mut value=pair; assert_eq!(*foo(&mut value),pair.1); *foo(&mut value)=-11;
        assert_eq!(value,(pair.0,-11));
    }
}
#[test] fn writes_through_returned_reference() {
    let mut value=(99,0); for n in 0..7 { *foo(&mut value)=n; assert_eq!(value,(99,n)); }
}
