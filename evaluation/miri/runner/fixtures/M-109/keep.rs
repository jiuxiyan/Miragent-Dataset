// 新增独立检查（M-109，direct 范围）。保持项直接调用候选自己的 trait 对象方法：
// 以 Box<dyn T1> 为接收器调用 method1，由对象的 vtable 动态分派到候选的实现，
// 观察每个载荷经动态分派后是否正常返回。方法没有返回值、不写入外部状态，
// 接收器载荷不可从外部观察。i32 的全部比特模式都是合法值，<i32 as T1>::method1 的
// 函数体为空，所以任意载荷都应完成。原版的 trait T1 与 impl T1 for i32 和修复后相同、
// vtable 匹配，这条调用路径对原版有定义，因此同一份测试在原版与参考上各跑一次作正对照。
// 观察按测试名排序后的执行顺序登记：obs1、obs2。

// 观察 1：边界载荷经动态分派全部完成
#[test]
fn keep_boundary_payloads_dispatch() {
    let mut completed = 0;
    for x in [i32::MIN, i32::MIN + 1, -1, 0, 1, i32::MAX - 1, i32::MAX] {
        let obj: Box<dyn T1> = Box::new(x);
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| obj.method1())).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 7, 6);
}

// 观察 2：连续区间内的每个载荷经动态分派全部完成
#[test]
fn keep_dense_payload_range_dispatch() {
    let mut completed = 0;
    for x in -256..256 {
        let obj: Box<dyn T1> = Box::new(x);
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| obj.method1())).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 512, 511);
}
