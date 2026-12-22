// 新增独立检查（M-113，direct 范围）。只观察类型 Foo 的字节编码（Foo -> u8 方向），不调用 main。
// 四个变体值本身都是有效值，读回它们的字节编码有定义，原版与修复版相同，所以同一份保持项
// 可以在原版与参考上各运行一次做双端正对照；main 的完成性由继承测试 repaired_entry_completes
// 只在参考端与候选端检查。编码只取决于类型声明，official-weakened 与 default-strict 下预期相同。

// 观察 1：带负载变体的两个值的字节编码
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

// 观察 2：两个无负载变体的字节编码：判别值为 2 与 4，中间的 3 不是有效编码
#[test]
fn keep_b_unit_variants_encode_around_the_hole() {
    let encode = |value: Foo| unsafe { std::mem::transmute::<Foo, u8>(value) };
    __miragent_observe("obs2", [encode(Foo::Var1), encode(Foo::Var3)], [2, 4], [2, 3]);
}
