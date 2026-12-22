#[test] fn repaired_entry_completes() { main(); }
#[test] fn lengths_and_contents_match_every_boundary() {
    for mid in 0..=5 {
        let mut data=[10,20,30,40,50]; let before=data;
        let (left,right)=safe::split_at_mut(&mut data,mid);
        assert_eq!(left,&before[..mid]); assert_eq!(right,&before[mid..]);
        assert_eq!((left.len(),right.len()),(mid,5-mid));
    }
}
#[test] fn writes_are_disjoint_and_cover_the_source() {
    let mut data=[0,1,2,3,4,5]; let (left,right)=safe::split_at_mut(&mut data,2);
    left.copy_from_slice(&[8,9]); right.copy_from_slice(&[10,11,12,13]);
    assert_eq!(data,[8,9,10,11,12,13]);
}
#[test] fn out_of_range_mid_panics() {
    let mut data=[1,2,3]; let result=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||{let _=safe::split_at_mut(&mut data,4);}));
    assert!(result.is_err());
}
