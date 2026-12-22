// 新增独立普通行为检查（direct 范围）。只调用保留接口 dealloc_while_running，输入全是栈上的 i32：
// 原版的函数体在这样的合法输入上有定义，所以同一份检查可以在原版与参考上各跑一遍做正对照。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2。

// 观察 1：连续两次调用，每次恰好执行回调一次，被引用的 i32 保持不变
#[test]
fn keep_once_per_call_and_preserved() {
    let mut first = 6;
    let mut second = -3;
    let count = std::cell::Cell::new(0);
    // 字段 0 是 &mut i32：先经它把 first 加一，再把这个 Newtype 按值传入
    let pair = Newtype(&mut first, 11);
    *pair.0 += 1;
    dealloc_while_running(pair, || count.set(count.get() + 1));
    dealloc_while_running(Newtype(&mut second, -7), || count.set(count.get() + 1));
    __miragent_observe("obs1", (count.get(), first, second), (2, 7, -3), (1, 7, -3));
}

// 观察 2：回调的 panic 必须传播给调用者，被引用的 i32 保持不变
#[test]
fn keep_panic_propagates() {
    let mut value = 4;
    let unwound = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        dealloc_while_running(Newtype(&mut value, 2), || panic!("callback raised a panic"));
    }))
    .is_err();
    __miragent_observe("obs2", (unwound, value), (true, 4), (false, 4));
}
