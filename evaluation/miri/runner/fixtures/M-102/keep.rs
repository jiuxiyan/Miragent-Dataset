// Preservation tests for M-102.






#[derive(Debug)]
struct OnlyDefaults;

impl PartialEq<i32> for OnlyDefaults {
    fn eq(&self, _other: &i32) -> bool {
        false
    }
}

impl Foo for OnlyDefaults {}
impl Bar for OnlyDefaults {}
impl Baz for OnlyDefaults {}


#[test]
fn keep_default_slots_without_overrides() {
    let value = OnlyDefaults;
    let baz: &dyn Baz = &value;
    let bar: &dyn Bar = baz;
    let foo: &dyn Foo = bar;
    __miragent_observe(
        "obs1",
        (Foo::a(foo), Foo::z(foo), Foo::y(foo), Bar::b(bar), Bar::w(bar), Baz::c(baz)),
        (10, 11, 12, 20, 21, 30),
        (10, 11, 12, 10, 21, 30),
    );
}


#[test]
fn keep_i32_slots_through_upcast_chain() {
    let x = -18i32;
    let baz: &dyn Baz = &x;
    let bar: &dyn Bar = baz;
    let foo: &dyn Foo = bar;
    __miragent_observe(
        "obs2",
        (foo.a(), foo.z(), foo.y(), bar.b(), bar.w(), baz.c()),
        (100, 11, 12, 200, 21, 300),
        (100, 12, 11, 200, 21, 300),
    );
}


#[test]
fn keep_supertrait_eq_slot_through_upcast() {
    let x = -18i32;
    let baz: &dyn Baz = &x;
    let bar: &dyn Bar = baz;
    let foo: &dyn Foo = bar;
    __miragent_observe(
        "obs3",
        (foo.eq(&x), foo.eq(&(x + 1))),
        (true, false),
        (true, true),
    );
}
