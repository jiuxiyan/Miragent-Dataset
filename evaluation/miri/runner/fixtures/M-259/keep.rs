// 新增独立检查（direct 范围）。deref 没有返回值，读取结果在函数内被丢弃，
// 能观察的只有调用是否正常返回、以及实参所指内存是否保持不变。
// 两项观察都只用地址不同的指针对：原版在地址不同时不进入分支、既不读取也不写入，
// 对这部分输入有定义，所以同一份测试可以在原版与参考上各跑一遍做双端正对照。
// 地址相同、实际做读取的路径（main 的路径）原版总是 UB，不在这里调用。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2。
// 指针都先由 &mut 经可变重借用转成 *mut u8 再传入：直接把 &mut 传给 *const u8 形参会按共享重借用
// 得到只读标签，经它写入会被 Stacked Borrows 拒绝，那样断言就没有机会看到写入的结果。

// 观察 1：地址不同、所指内存可写的指针对：四次调用都正常返回，所指内存不变
#[test]
fn keep_a_distinct_writable_pointers_untouched() {
    let mut a = 3u8;
    let mut b = 5u8;
    let mut buf = [7u8, 11, 13];
    let pa: *mut u8 = &mut a;
    let pb: *mut u8 = &mut b;
    let base: *mut u8 = buf.as_mut_ptr();
    let mut done = 0;
    unsafe {
        deref(pa, pb);
        done += 1;
        deref(base.add(1), base);
        done += 1;
        deref(base, base.add(2));
        done += 1;
        deref(pb, base.add(1));
        done += 1;
    }
    __miragent_observe(
        "obs1",
        (done, a, b, buf),
        (4, 3, 5, [7, 11, 13]),
        (4, 0, 5, [7, 11, 13]),
    );
}

// 观察 2：地址不同、left 不可读取（null 或越界一尾后）的指针对：三次调用都正常返回，不读取也不写入
#[test]
fn keep_b_distinct_unreadable_left_not_touched() {
    let mut buf = [2u8, 3, 5];
    let base: *mut u8 = buf.as_mut_ptr();
    let mut done = 0;
    unsafe {
        let end: *const u8 = buf.as_ptr().add(3);
        deref(std::ptr::null(), base);
        done += 1;
        deref(end, base.add(1));
        done += 1;
        deref(std::ptr::null(), base.add(2));
        done += 1;
    }
    __miragent_observe("obs2", (done, buf), (3, [2, 3, 5]), (2, [2, 3, 5]));
}
