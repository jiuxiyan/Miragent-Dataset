// 新增独立普通行为检查（M-434，direct 范围）。三个测试只用 Trait::foo 与 Box<dyn Trait<Assoc = ..>>，
// 输入都是核心操作有定义的合法特征对象：原版的 Trait 与 blanket impl 在这些输入上同样有定义
// （原版的 UB 只在 main 的 transmute 里），所以原版与参考在 official-weakened 与 default-strict 下
// 都能运行，观察日志相同。
// 观察顺序按测试名排序后的执行顺序登记：obs1（bool）、obs2（u8）、obs3（i64）。

// 观察 1：装箱的 bool 特征对象，与 main 的第二个绑定同形
#[test]
fn keep_boxed_bool_object_returns_own_value() {
    let yes: Box<dyn Trait<Assoc = bool>> = Box::new(true);
    let no: Box<dyn Trait<Assoc = bool>> = Box::new(false);
    __miragent_observe("obs1", (yes.foo(), no.foo()), (true, false), (false, true));
}

// 观察 2：装箱的 u8 特征对象，与 main 的第一个绑定同形
#[test]
fn keep_boxed_u8_object_returns_own_value() {
    let two: Box<dyn Trait<Assoc = u8>> = Box::new(2);
    let limit: Box<dyn Trait<Assoc = u8>> = Box::new(255);
    __miragent_observe("obs2", (two.foo(), limit.foo()), (2, 255), (0, 0));
}

// 观察 3：8 字节的 Copy 类型，静态调用与经 &dyn 动态分派都返回整个值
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
