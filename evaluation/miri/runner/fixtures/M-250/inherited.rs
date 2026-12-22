#[test] fn repaired_entry_completes() { main(); }
#[test] fn copies_distinct_arrays_exactly() {
    for mut source in [[0,0,0,0],[1,2,3,4],[i32::MIN,-1,1,i32::MAX]] {
        let before=source; let mut dest=[9,8,7,6]; self_copy(&mut dest,&mut source);
        assert_eq!(dest,before); assert_eq!(source,before);
    }
}
#[test] fn repeated_copies_track_latest_source() {
    let mut dest=[0;4]; let mut a=[4,3,2,1]; let mut b=[-4,-3,-2,-1];
    self_copy(&mut dest,&mut a); assert_eq!(dest,a); self_copy(&mut dest,&mut b); assert_eq!(dest,b);
}
