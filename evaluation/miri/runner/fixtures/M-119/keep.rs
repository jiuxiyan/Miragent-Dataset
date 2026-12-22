// 新增独立普通行为检查（M-119，direct 范围）。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
// 三个测试都只直接调用候选自己的 change_arg，不调用 main：原版的 change_arg 在任意 i32 上都有定义，
// UB 只出现在原版 main 里，所以同一份测试在原版上有定义，可以双端运行。
// 旧测试用过的输入是 i32::MIN、-1、0、42、i32::MAX 与 7，这里刻意换用别的值。
// 每次调用都用 catch_unwind 包住并计数：被调函数 panic 时计不上这一次，由登记的观察报出。

// 观察 1：绝对值很大的输入（含紧贴 i32 两端的值），按值调用都正常完成
#[test]
fn keep_call_completes_on_large_magnitudes() {
    let mut completed = 0;
    for x in [1000, -1000, 1 << 20, -(1 << 20), 65535, -65536, i32::MIN + 1, i32::MAX - 1] {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| change_arg(S(x)))).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}

// 观察 2：绝对值很小的正负输入，按值调用都正常完成
#[test]
fn keep_call_completes_on_small_values() {
    let mut completed = 0;
    for x in [1, 2, 3, 4, 5, 6, 8, 9, -2, -3] {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| change_arg(S(x)))).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 10, 9);
}

// 观察 3：调用不改变调用方自己持有的值
#[test]
fn keep_caller_state_unchanged() {
    let kept = S(5);
    let mut completed = 0;
    for x in [11, -11] {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| change_arg(S(x)))).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs3", (completed, kept.0), (2, 5), (2, 0));
}
