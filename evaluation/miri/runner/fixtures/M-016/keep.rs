// 新增独立检查（direct 范围）。只经保留接口 LEAK 与 unknown_code_2 观察核心操作：经泄露的原始指针写入 7。
// 测试自己把 LEAK 指向一个存活的局部 i32（由 &mut 派生，带写权限），再调用 unknown_code_2。该输入在核心操作的
// 有定义范围内，原版与参考的 unknown_code_2 逐字相同，所以同一份检查在两端都有定义；不调用 main。
// 观察按测试名排序后的执行顺序登记：obs1，然后 obs2。

// 观察 1：LEAK 所指的 i32 被写成 7
#[test]
fn keep_leaked_pointer_is_written() {
    let mut probe = 1;
    unsafe {
        LEAK = &mut probe as *mut i32;
        unknown_code_2();
    }
    __miragent_observe("obs1", probe, 7, 1);
}

// 观察 2：只写 LEAK 所指的那一个元素，相邻元素不受影响
#[test]
fn keep_write_stays_inside_the_pointed_slot() {
    let mut cells = [1, 2, 3];
    unsafe {
        LEAK = &mut cells[1] as *mut i32;
        unknown_code_2();
    }
    __miragent_observe("obs2", cells, [1, 7, 3], [1, 7, 7]);
}
