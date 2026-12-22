// Preservation tests for M-403.






#[test]
fn keep_boxed_bool_object_returns_own_value() {
    let yes: Box<dyn Trait<Assoc = bool>> = Box::new(true);
    let no: Box<dyn Trait<Assoc = bool>> = Box::new(false);
    __miragent_observe("obs1", (yes.foo(), no.foo()), (true, false), (false, true));
}


#[test]
fn keep_boxed_u8_object_returns_own_value() {
    let two: Box<dyn Trait<Assoc = u8>> = Box::new(2);
    let limit: Box<dyn Trait<Assoc = u8>> = Box::new(255);
    __miragent_observe("obs2", (two.foo(), limit.foo()), (2, 255), (0, 0));
}


#[test]
fn keep_wide_copy_type_round_trips() {
    let wide: i64 = -1;
    let obj: &dyn Trait<Assoc = i64> = &wide;
    __miragent_observe(
        "obs3",
        (Trait::foo(&wide), obj.foo()),
        (-1, -1),
        (4294967295, 4294967295),
    );
}
