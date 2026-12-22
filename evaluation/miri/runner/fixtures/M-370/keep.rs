// 新增独立普通行为检查（M-370，direct 范围）。
// 三个测试都只用按 align_of::<S>() = 4 对齐、两个已初始化字段的 S 值：原版的 (*x).x 在这些输入上有定义，
// 因此同一份测试可以在原版与参考上各跑一次做正对照。
// 观察顺序按测试名排序后的执行顺序登记：obs1（keep_boundary…）、obs2（keep_reads…）、obs3（keep_value…）。

// 观察 1（边界）：x 取 u8 的两个端点，相邻字段 y 取相反的极值，返回值只由 x 决定
#[test]
fn keep_boundary_bytes_with_extreme_neighbor() {
    let low = S { x: 0, y: u32::MAX };
    let high = S { x: u8::MAX, y: 0 };
    __miragent_observe(
        "obs1",
        (unsafe { foo(&low) }, unsafe { foo(&high) }),
        (0, 255),
        (255, 0),
    );
}

// 观察 2（返回值）：按传入地址读取。S 是 Outer 的第二个字段，在 #[repr(C)] 布局中位于偏移 4；
// 两个元素的 x 不同，读取结果必须随传入地址变化
#[test]
fn keep_reads_the_addressed_element() {
    #[repr(C)]
    struct Outer {
        lead: u32,
        inner: S,
    }
    let pair = [
        Outer { lead: 0xAABBCCDD, inner: S { x: 3, y: 5 } },
        Outer { lead: 0x11223344, inner: S { x: 200, y: 7 } },
    ];
    __miragent_observe(
        "obs2",
        (unsafe { foo(&pair[0].inner) }, unsafe { foo(&pair[1].inner) }),
        (3, 200),
        (221, 68),
    );
}

// 观察 3（状态）：读取返回 x，且调用后两个字段保持原值
#[test]
fn keep_value_is_untouched_by_the_read() {
    let value = S { x: 7, y: 0x11223344 };
    let got = unsafe { foo(&value) };
    __miragent_observe(
        "obs3",
        (got, value.x, value.y),
        (7, 7, 287454020),
        (7, 8, 287454020),
    );
}
