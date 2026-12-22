// 新增独立检查（M-422，direct 范围）。只观察 NonZero 类型的有效范围是否仍从 1 起，不调用 main。
// 这两个大小只取决于类型声明，原版与修复版的类型声明相同，原版在这些量上有定义，所以同一份保持项
// 可以在原版与参考上各运行一次做双端正对照；main 的完成性由继承测试 repaired_entry_completes
// 只在参考端与候选端检查。范围声明不依赖任何 Miri 选项，default-strict 下预期相同。

// 观察 1：声明范围内 0 不是有效值，Option<NonZero<u32>> 拿它当 None 的判别值；
//         没有空位的 Option<u32> 只能另加判别值并补齐到 8 字节
#[test]
fn keep_valid_range_leaves_zero_as_a_niche() {
    let sizes = (
        std::mem::size_of::<Option<NonZero<u32>>>(),
        std::mem::size_of::<Option<u32>>(),
    );
    __miragent_observe("obs1", sizes, (4, 8), (8, 8));
}
