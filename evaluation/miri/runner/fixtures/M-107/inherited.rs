#[test] fn repaired_entry_completes() { main(); }
#[test] fn overwrites_distinct_targets_with_zero() {
    for initial in [i32::MIN,-1,0,17,i32::MAX] { let mut target=S(initial); callee(S(42),&mut target); assert_eq!(target.0,0); }
}
#[test] fn independent_calls_do_not_share_state() {
    let mut a=S(8); let mut b=S(9); callee(S(42),&mut a); callee(S(42),&mut b); assert_eq!((a.0,b.0),(0,0));
}
