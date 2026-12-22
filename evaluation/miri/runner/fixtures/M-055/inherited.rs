#[test] fn repaired_entry_completes() { main(); }
#[test] fn both_paths_select_field_zero() {
    for pair in [(0,1),(-7,99),(i32::MIN,i32::MAX)] {
        let value=pair; let base=&value as *const (i32,i32); let expected=std::ptr::addr_of!(value.0);
        for got in [direct_raw(base),via_ref(base)] { assert_eq!(got,expected); unsafe { assert_eq!(*got,pair.0); } }
        assert_eq!(value,pair);
    }
}
#[test] fn results_follow_each_allocation() {
    let a=(4,5); let b=(6,7); assert_ne!(direct_raw(&a),direct_raw(&b));
    unsafe { assert_eq!(*via_ref(&a),4); assert_eq!(*via_ref(&b),6); }
}
