#[test] fn repaired_entry_completes() { main(); }
#[test] fn dynamic_dispatch_preserves_each_slot() {
    let x=0i32; let baz:&dyn Baz=&x;
    assert_eq!((baz.a(),baz.z(),baz.y(),baz.b(),baz.w(),baz.c()),(100,11,12,200,21,300));
}
#[test] fn direct_dispatch_matches_trait_objects() {
    let x=7i32; assert_eq!((Foo::a(&x),Foo::z(&x),Foo::y(&x)),(100,11,12));
    assert_eq!((Bar::b(&x),Bar::w(&x),Baz::c(&x)),(200,21,300));
}
