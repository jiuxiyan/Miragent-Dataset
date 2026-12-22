// 新增独立普通行为检查（M-057，direct 范围）。观察顺序按测试名排序后的执行顺序登记：
// keep_boxed_sequence（obs1）、keep_stack_sequence（obs2）、keep_two_adapters_interleave（obs3）。
// 三项都只在不移动适配器的前提下调用 next：协程完成后再次调用 next 会去恢复已完成的协程，
// 不在合法用法之内，所以每个适配器最多调用两次。原版在这种用法下同样有定义，
// 因此原版与参考版都可以运行这三个测试。

// 观察 1：按原 main 的形状放进 Box，依次调用 next
#[test]
fn keep_boxed_sequence() {
    let mut it = Box::new(CoroutineIteratorAdapter(firstn()));
    let first = it.next();
    let second = it.next();
    __miragent_observe("obs1", (first, second), (Some(0u64), None), (Some(0u64), Some(1u64)));
}

// 观察 2：适配器直接放在局部变量里（不经 Box），只要地址不变同样成立
#[test]
fn keep_stack_sequence() {
    let mut it = CoroutineIteratorAdapter(firstn());
    let first = it.next();
    let second = it.next();
    __miragent_observe("obs2", (first, second), (Some(0u64), None), (Some(1u64), None));
}

// 观察 3：两个独立适配器交错调用，各自从 0 开始、各自只产出一项
#[test]
fn keep_two_adapters_interleave() {
    let mut a = Box::new(CoroutineIteratorAdapter(firstn()));
    let mut b = Box::new(CoroutineIteratorAdapter(firstn()));
    let a1 = a.next();
    let b1 = b.next();
    let a2 = a.next();
    let b2 = b.next();
    __miragent_observe(
        "obs3",
        (a1, b1, a2, b2),
        (Some(0u64), Some(0u64), None, None),
        (Some(0u64), Some(1u64), None, None),
    );
}
