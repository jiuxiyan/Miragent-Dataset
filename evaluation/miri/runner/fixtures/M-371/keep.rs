// 新增独立普通行为检查（M-371，direct 范围）。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
// obs2、obs3 只经 16 字节对齐、指向已初始化 Aligned 值的指针调用原题的 foo；obs1 只读取类型的布局量。
// 原版的 foo 与类型定义和参考完全相同，在这些输入上同样有定义，因此原版与参考版都可以运行。
// 除调用 unsafe fn 接口外不使用 unsafe。

// 观察 1：类型布局不变量。父结构体对齐 16、大小 32，packed.x 位于偏移 16（16 字节边界），Packed 自身对齐 1
#[test]
fn keep_invariants_of_type_layout() {
    __miragent_observe(
        "obs1",
        (
            std::mem::align_of::<Aligned>(),
            std::mem::size_of::<Aligned>(),
            std::mem::offset_of!(Aligned, packed.x),
            std::mem::align_of::<Packed>(),
        ),
        (16, 32, 16, 1),
        (1, 17, 16, 1),
    );
}

// 观察 2：字段选择。结构体内每个字节互不相同，foo 必须返回 packed.x
#[test]
fn keep_reads_nested_x_among_distinct_bytes() {
    let value = Aligned {
        _pad: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
        packed: Packed { _pad: [21, 22, 23, 24, 25], x: 26 },
    };
    __miragent_observe("obs2", unsafe { foo(&value) }, 26, 25);
}

// 观察 3：指针指向数组中间元素（首地址 + 64 字节）时，读取的是该元素的 packed.x
#[test]
fn keep_selects_pointed_element_of_array() {
    let mut mem = [Aligned { _pad: [0; 11], packed: Packed { _pad: [0; 5], x: 5 } }; 4];
    mem[2].packed = Packed { _pad: [9; 5], x: 200 };
    __miragent_observe("obs3", unsafe { foo(&mem[2]) }, 200, 5);
}
