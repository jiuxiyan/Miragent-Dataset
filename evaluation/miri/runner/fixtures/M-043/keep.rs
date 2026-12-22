// 新增独立检查（M-043）。原版 foo 对任何输入都是 UB（经裸指针派生共享引用之后，再经同一裸指针写入，
// 然后返回已失效的引用），这些测试无法在原版上运行，所以没有双端正对照；全部在参考与候选上运行，
// 预期由 foo 的接口契约推出：返回指向 x 第二个分量的共享引用，不改变 x。
// 前三个观察只调用保留接口 foo，不调用 main；第四个观察入口可重复完成。
// 观察按测试名排序后的执行顺序登记：obs1、obs2、obs3（keep_a），obs4（keep_b）。

// 观察 1、2、3：返回的引用与调用前取得的 x.1 地址相同，读到的仍是第二个分量；调用后元组不变
#[test]
fn keep_a_returned_reference_aliases_second_field() {
    let mut value = (6, -8);
    let field = std::ptr::addr_of!(value.1);
    let (r,) = foo(&mut value);
    let same_location = std::ptr::eq(r, field);
    __miragent_observe("obs1", same_location, true, false);
    __miragent_observe("obs2", *r, -8, 6);
    __miragent_observe("obs3", value, (6, -8), (42, 23));
}

// 观察 4：入口连续调用 8 次都正常完成
#[test]
fn keep_b_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs4", completed, 8, 7);
}
