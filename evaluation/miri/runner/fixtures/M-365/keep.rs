// 新增独立检查（M-365，direct 范围）。保持项直接调用候选自己的 Foo::add，实参是合法输入：指向存活、已初始化的 Foo 的
// 可变引用，以及使 self.0 + n 不溢出 u64 的 n。add 的契约是返回 self.0 + n 且不改写接收者；原版 add 在这些输入上有定义，
// 原版与参考两端都可以运行（双端正对照）。
// 原版 main 没有合法路径（写入落在接收者两阶段借用的保留期间），所以保持项不调用 main；入口是否完成由继承的旧测试
// repaired_entry_completes 检查。旧测试只用了小数值与 u64::MAX-20 + 19；这里补 u64 顶端边界（加 1、加 0 都不溢出）、
// 超过 32 位的操作数，以及接收者在多次调用之后保持原值。
// 观察按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：顶端边界附近的不溢出求和——u64::MAX - 2 加 1、u64::MAX - 1 加 0，都得到 u64::MAX - 1
#[test]
fn keep_a_sum_at_upper_boundary() {
    let mut near = Foo(u64::MAX - 2);
    let up = near.add(1);
    let mut top = Foo(u64::MAX - 1);
    let same = top.add(0);
    __miragent_observe("obs1", (up, same), (u64::MAX - 1, u64::MAX - 1), (u64::MAX, u64::MAX - 1));
}

// 观察 2：两个操作数都超过 32 位，和的高位不能丢（完全限定路径调用）
#[test]
fn keep_b_sum_keeps_upper_bits() {
    let mut value = Foo(1 << 40);
    let wide = Foo::add(&mut value, 1 << 33);
    __miragent_observe("obs2", wide, (1 << 40) + (1 << 33), 0);
}

// 观察 3：接收者初值 3，n 取 0、1、u64::MAX - 4，三次调用的返回值依次为 3、4、u64::MAX - 1，之后接收者仍为 3
#[test]
fn keep_c_receiver_preserved_across_calls() {
    let mut value = Foo(3);
    let mut results = [0u64; 3];
    for (i, n) in [0u64, 1, u64::MAX - 4].iter().enumerate() {
        results[i] = value.add(*n);
    }
    __miragent_observe("obs3", (value.0, results), (3, [3, 4, u64::MAX - 1]), (0, [3, 4, u64::MAX - 1]));
}
