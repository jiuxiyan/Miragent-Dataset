#[test] fn repaired_entry_completes() { main(); }
#[test] fn both_entry_points_write_zero_and_return_thirteen() {
    for initial in [-9,0,51] {
        let mut a=initial; assert_eq!(myfun(&mut a),13); assert_eq!(a,0);
        let mut b=initial; assert_eq!(myfun2(&mut b),13); assert_eq!(b,0);
    }
}
#[test] fn repeated_delegation_is_stable() {
    let mut value=88; for _ in 0..6 { value=88; assert_eq!(myfun(&mut value),13); assert_eq!(value,0); }
}
