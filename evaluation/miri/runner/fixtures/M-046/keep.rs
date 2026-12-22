// 新增独立普通行为检查（direct 范围）。核心操作在 helper 里：先把自己持有的格子（val）写成 10，
// 再把 20 写到 ptr 所指的格子，最后读出并返回 val 自己格子的值。原版只在 ptr 指向另一个存活的
// Cell（与 val 不同址）时有定义，所以这里全部用不同址的指针；同址输入由继承的旧测试在候选端检查。
// 本模块只使用保留接口 helper 与标准库，观察值都是普通的值类型。
// 预期与配置无关：official-strict-provenance 与 default-strict 下相同。

// 观察 1、2：不同址时返回自己格子的值 10，被指格子被写成 20
#[test]
fn keep_independent_pointer_writes_other_cell() {
    let other = Cell::new(77);
    let result = helper(Box::new(Cell::new(9)), &other);
    __miragent_observe("obs1", result, 10, 20);
    __miragent_observe("obs2", other.get(), 20, 77);
}

// 观察 3、4：两个格子的初值取到字节边界（0 与 255）时，结果仍与初值无关
#[test]
fn keep_result_is_independent_of_initial_values() {
    let mut results = [0u8; 3];
    let mut others = [0u8; 3];
    for (i, (initial, other_initial)) in [(0u8, 255u8), (255, 0), (25, 25)].into_iter().enumerate() {
        let other = Cell::new(other_initial);
        results[i] = helper(Box::new(Cell::new(initial)), &other);
        others[i] = other.get();
    }
    __miragent_observe("obs3", results, [10, 10, 10], [20, 20, 20]);
    __miragent_observe("obs4", others, [20, 20, 20], [255, 0, 25]);
}
