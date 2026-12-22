// 新增独立普通行为检查（direct 范围）。三个观察按测试名排序后的执行顺序登记。
// 三个测试只调用 safe、不调用 main：原版 main 没有合法路径，而原版 safe 对互不别名的
// 两个 i32 位置有定义，所以同一份测试在原版与修复后的程序上都能运行。
// 观察值不依赖借用模型：stacked-borrows 与 tree-borrows 两个配置下预期相同。

// 观察 1：同一分配内相邻的两个位置各写入一次，其余元素不变
#[test]
fn keep_adjacent_places_in_one_allocation() {
    let mut data = [7, 8, 9, 10];
    // head = data[..2]、tail = data[2..]：两段互不重叠，head[1] 与 tail[0] 是相邻的两个元素
    let (head, tail) = data.split_at_mut(2);
    safe(&mut head[1], &mut tail[0]);
    __miragent_observe("obs1", data, [7, 1, 2, 10], [7, 2, 1, 10]);
}

struct Pair {
    first: i32,
    second: i32,
}

// 观察 2：同一结构体的两个字段作为两个实参
#[test]
fn keep_distinct_fields_of_one_struct() {
    let mut pair = Pair { first: -5, second: 6 };
    safe(&mut pair.first, &mut pair.second);
    __miragent_observe("obs2", (pair.first, pair.second), (1, 2), (-5, 6));
}

// 观察 3：同一对位置改写初值后重新借用并再次调用
#[test]
fn keep_repeated_calls_on_same_places() {
    let mut left = 100;
    let mut right = -100;
    safe(&mut left, &mut right);
    left = 40;
    right = -9;
    safe(&mut left, &mut right);
    __miragent_observe("obs3", (left, right), (1, 2), (40, -9));
}
