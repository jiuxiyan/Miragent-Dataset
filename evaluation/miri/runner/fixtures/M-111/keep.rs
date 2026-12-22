// 新增独立检查（M-111，direct 范围）。保持项直接使用候选自己的 trait 定义与 i32 实现：
// 在测试里构造 &dyn Baz，再按语言允许的 upcast 得到 &dyn Bar 与 &dyn Foo，
// 观察经上转型后的对象调用各方法时的分派结果。原题除 main 以外的 trait 定义与实现
// 不含任何违规操作，同样的调用在原版上有定义，所以同一份测试在原版与参考上各跑一次作正对照。
// 观察按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 一个不覆盖任何方法的类型：六个方法都走各 trait 的默认方法体。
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

// 观察 1：没有任何覆盖时，三层 trait 的默认方法返回值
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

// 观察 2：i32 的 trait 对象经 dyn Baz → dyn Bar → dyn Foo 上转型后的分派结果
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

// 观察 3：supertrait PartialEq<i32> 经上转型后的 dyn Foo 对象分派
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
