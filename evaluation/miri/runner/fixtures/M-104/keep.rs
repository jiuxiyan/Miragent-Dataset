// Preservation tests for M-104.





#[test]
fn keep_a_payload_values_encode_as_booleans() {
    let encode = |value: Foo| unsafe { std::mem::transmute::<Foo, u8>(value) };
    __miragent_observe(
        "obs1",
        [encode(Foo::Var2(false)), encode(Foo::Var2(true))],
        [0, 1],
        [1, 0],
    );
}


#[test]
fn keep_b_unit_variants_encode_around_the_hole() {
    let encode = |value: Foo| unsafe { std::mem::transmute::<Foo, u8>(value) };
    __miragent_observe("obs2", [encode(Foo::Var1), encode(Foo::Var3)], [2, 4], [2, 3]);
}
