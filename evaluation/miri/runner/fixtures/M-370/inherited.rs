#[test] fn repaired_entry_completes() { main(); }
#[test] fn reads_x_from_aligned_structs() {
    for x in [0u8,1,127,255] { let value=S{x,y:0x11223344}; assert_eq!(unsafe { foo(&value) },x); assert_eq!(value.y,0x11223344); }
}
#[test] fn ignores_neighboring_y() {
    for y in [0u32,1,u32::MAX] { let value=S{x:77,y}; assert_eq!(unsafe { foo(&value) },77); }
}
