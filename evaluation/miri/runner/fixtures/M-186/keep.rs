// 新增独立检查（direct 范围）。deref_meta 的返回类型是 ()，没有可观察的数值；
// 保持项只观察它在核心操作有定义的输入上是否正常返回（不 panic、无 UB）。
// 三个输入都是已初始化的薄指针，原版的 deref_meta 在其上同样有定义
// （原版只有 main 里传入未初始化内存的那一次调用非法），所以同一份观察在原版与
// 参考上结果相同；official-weakened 与 default-strict 两个配置下也相同。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：指向存活局部变量的非 null 薄指针（与 main 的形状一致，存放在 MaybeUninit 里）
#[test]
fn keep_a_accepts_nonnull_thin_pointer() {
    let x = 5i32;
    let p = std::mem::MaybeUninit::<*const i32>::new(&x as *const i32);
    let completed = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe { deref_meta(p.as_ptr()) })).is_ok();
    __miragent_observe("obs1", completed, true, false);
}

// 观察 2：值为 null 的薄指针（薄指针的元数据恒为 ()，与指针的值无关）
#[test]
fn keep_b_accepts_null_thin_pointer() {
    let q = std::ptr::null::<i32>();
    let completed = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe { deref_meta(&q) })).is_ok();
    __miragent_observe("obs2", completed, true, false);
}

// 观察 3：已经悬垂的薄指针（元数据读取只载入指针值，不解引用它）
#[test]
fn keep_c_accepts_dangling_thin_pointer() {
    let q = {
        let y = 1i32;
        &y as *const i32
    };
    let completed = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe { deref_meta(&q) })).is_ok();
    __miragent_observe("obs3", completed, true, false);
}
