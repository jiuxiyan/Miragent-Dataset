// 新增独立检查（direct 范围，M-410）。只调用保留接口 switch_int，传入合法 char 的指针：
// 原版 main 把存放 u32::MAX 的位置当作 char 读入，没有有定义的路径；原版的 switch_int 对任何
// 合法 char 都有定义，所以同一份测试可以在原版与参考上各跑一遍做正对照。
// switch_int 的全部可观察行为只有两种：正常返回（不 panic），以及所指字符保持不变。
// 安全代码里构造不出非法的 32 位编码，所以这里只能用合法 char（任何 char 类型的值都是标量值）。
// 两项观察都不含写入，与检查开关无关：official-weakened 与 default-strict 下预期相同。

// 观察 1：Unicode 标量值区间的边界（代理项区间两侧、基本多文种平面之外）都是合法 char，
// switch_int 对它们必须正常返回。
#[test]
fn keep_accepts_scalar_value_boundaries() {
    let mut completed = 0;
    for value in ['\u{D7FF}', '\u{E000}', '\u{FFFD}', '\u{10000}'] {
        let ok = std::panic::catch_unwind(|| switch_int(&value)).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 4, 3);
}

// 观察 2：按登记的签名以显式的 *const char 实参调用（ASCII 的最后一个码位与其后的第一个码位），
// 调用之后所指字符保持不变。
#[test]
fn keep_takes_explicit_raw_pointers() {
    let a = '\u{7F}';
    let b = '\u{80}';
    let pa: *const char = &a;
    let pb: *const char = std::ptr::from_ref(&b);
    switch_int(pa);
    switch_int(pb);
    __miragent_observe("obs2", (a as u32, b as u32), (0x7F, 0x80), (0xFFFD, 0x80));
}
