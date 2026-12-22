#[test] fn repaired_entry_completes() { main(); }
#[test] fn reads_nested_x() {
    for x in [0u8,1,127,255] {
        let value=Aligned{_pad:[3;11],packed:Packed{_pad:[4;5],x}}; assert_eq!(unsafe { foo(&value) },x);
    }
}
#[test] fn ignores_parent_padding() {
    for pad in [[0;11],[1;11],[255;11]] {
        let value=Aligned{_pad:pad,packed:Packed{_pad:[7;5],x:61}}; assert_eq!(unsafe { foo(&value) },61);
    }
}
