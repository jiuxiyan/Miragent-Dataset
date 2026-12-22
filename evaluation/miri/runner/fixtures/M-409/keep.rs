// 新增独立普通行为检查（direct 范围）：只调用保留接口 cast，输入全部是合法 char。
// 原版 cast 在合法输入上有定义，所以同一份测试在原版与参考上各运行一遍作正对照。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：控制字符、ASCII 数字与符号、U+FFFD（u32::MAX 经 char::from_u32 校验后得到的合法字符）
#[test]
fn keep_ascii_control_and_replacement() {
    let replacement = char::from_u32(u32::MAX).unwrap_or(char::REPLACEMENT_CHARACTER);
    __miragent_observe(
        "obs1",
        (cast(&'\t'), cast(&'0'), cast(&'~'), cast(&replacement)),
        (9, 48, 126, 65533),
        (9, 48, 126, 253),
    );
}

// 观察 2：标量值范围的边界：代理区下方最后一个值、代理区上方第一个值、补充平面第一个值、char::MAX
#[test]
fn keep_scalar_boundaries() {
    __miragent_observe(
        "obs2",
        (cast(&'\u{d7ff}'), cast(&'\u{e000}'), cast(&'\u{10000}'), cast(&char::MAX)),
        (55295, 57344, 65536, 1114111),
        (55295, 57344, 0, 65535),
    );
}

// 观察 3：指向数组内部元素的指针（带偏移的指针）
#[test]
fn keep_values_inside_array() {
    let values = ['R', '\u{7f}', '中', '🦀', '\0'];
    __miragent_observe(
        "obs3",
        [
            cast(values.as_ptr()),
            cast(values[1..].as_ptr()),
            cast(values[2..].as_ptr()),
            cast(values[3..].as_ptr()),
            cast(values[4..].as_ptr()),
        ],
        [82, 127, 20013, 129408, 0],
        [82, 127, 20013, 129408, 129408],
    );
}
