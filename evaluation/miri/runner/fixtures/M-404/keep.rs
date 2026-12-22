// 新增独立普通行为检查（M-404，direct 范围）。两个测试只经保留接口 Trait::foo 调用默认方法 foo，
// 接收者都是合法构造的 dyn Trait<for<'a> fn(&'a ())> 特征对象：数据指针指向存活的值，虚表由 blanket impl
// impl<T, U> Trait<U> for T 生成，属于 <T as Trait<for<'a> fn(&'a ())>>。原版的 Trait、blanket impl 与 foo 的
// 函数体在这些输入上同样有定义（原版的 UB 只在 main 的 transmute 里），所以同一份保持项在原版与参考上
// 都能运行，观察日志相同；保持项不调用 main。
// foo 的函数体为空、返回 ()，可观察的只有“经特征对象分派后正常返回”：completed 在每次调用返回后加一；
// foo 若 panic，测试在该处失败，其后的观察不会被登记。
// 接收者类型刻意避开旧测试用过的 () 与 i32。
// 观察顺序按测试名排序后的执行顺序登记：obs1（keep_other_receiver_types_dispatch）、obs2（keep_wide_receiver_repeats_dispatch）。

// 观察 1：旧测试没有用到的三种接收者类型（bool 1 字节、char 4 字节、[u16; 3] 6 字节）各分派一次
#[test]
fn keep_other_receiver_types_dispatch() {
    let flag = true;
    let letter = 'x';
    let triple = [1u16, 2, 3];
    let objects: [&dyn Trait<for<'a> fn(&'a ())>; 3] = [&flag, &letter, &triple];
    let mut completed = 0;
    for object in objects {
        object.foo();
        completed += 1;
    }
    __miragent_observe("obs1", completed, 3, 2);
}

// 观察 2：8 字节的接收者经同一特征对象连续分派 8 次
#[test]
fn keep_wide_receiver_repeats_dispatch() {
    let wide = -1i64;
    let object: &dyn Trait<for<'a> fn(&'a ())> = &wide;
    let mut completed = 0;
    for _ in 0..8 {
        object.foo();
        completed += 1;
    }
    __miragent_observe("obs2", completed, 8, 7);
}
