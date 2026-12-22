#[test] fn repaired_entry_completes() { main(); }
#[test] fn blanket_impl_preserves_values() {
    assert_eq!(Trait::foo(&0u8),0); assert_eq!(Trait::foo(&255u8),255);
    assert_eq!(Trait::foo(&-17i32),-17); assert_eq!(Trait::foo(&'λ'),'λ'); assert_eq!(Trait::foo(&true),true);
    #[derive(Copy,Clone,Debug,PartialEq)] struct NoDefault(u8);
    assert_eq!(Trait::foo(&NoDefault(9)),NoDefault(9));
}
#[test] fn valid_trait_objects_dispatch_with_matching_output() {
    let x=41i32; let obj:&dyn Trait<Assoc=i32>=&x; assert_eq!(obj.foo(),41);
    let c='x'; let obj:&dyn Trait<Assoc=char>=&c; assert_eq!(obj.foo(),'x');
}
