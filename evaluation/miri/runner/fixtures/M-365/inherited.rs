#[test] fn repaired_entry_completes() { main(); }
#[test] fn adds_without_mutating_receiver() {
    for (a,b) in [(0,0),(1,2),(9,7),(u64::MAX-20,19)] {
        let mut value=Foo(a); assert_eq!(value.add(b),a+b); assert_eq!(value.0,a);
    }
}
#[test] fn repeated_calls_are_pure() {
    let mut value=Foo(40); for n in 0..10 { assert_eq!(value.add(n),40+n); assert_eq!(value.0,40); }
}
