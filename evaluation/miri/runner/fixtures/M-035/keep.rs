// 新增独立普通行为检查（M-035，direct 范围）。只用保留接口 dealloc_while_running 与 Newtype：
// 引用对象是普通局部变量，回调不释放任何内存。这些输入上原版与修复版都有定义。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2（keep_callback_once_referent_intact），
// obs3、obs4（keep_callback_panic_propagates）。

// 观察 1、2：回调按值捕获的 FnOnce 闭包在调用返回前恰好执行一次；引用对象保持不变（取 i32 的边界值）
#[test]
fn keep_callback_once_referent_intact() {
    let mut value = i32::MIN;
    let mut hits = 0usize;
    dealloc_while_running(Newtype(&mut value), || hits += 1);
    __miragent_observe("obs1", hits, 1, 0);
    __miragent_observe("obs2", value, i32::MIN, 0);
}

// 观察 3、4：回调里的 panic 沿调用栈展开到调用者；展开之后引用对象保持原值
#[test]
fn keep_callback_panic_propagates() {
    let mut value = 7;
    let unwound = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        dealloc_while_running(Newtype(&mut value), || panic!("keep: callback panicked"));
    }));
    __miragent_observe("obs3", unwound.is_err(), true, false);
    __miragent_observe("obs4", value, 7, 0);
}
