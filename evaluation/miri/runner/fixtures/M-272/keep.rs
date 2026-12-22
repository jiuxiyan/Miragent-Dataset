// 新增独立普通行为检查（M-272，direct 范围）。
// 三项观察都只用 P 指向独立存活字节的输入：原版的 HasDrop::drop 在这类输入上只读取、不弹出任何项，
// 所以同一份测试可以在原版与参考上各跑一次做正对照。读取结果被丢弃，外部只能观察丢弃正常完成、
// P 所指字节不被改写、P 自身在丢弃之后不变。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：连续 8 次丢弃元组，发布的字节保持不变
#[test]
fn keep_published_byte_survives_repeated_drops() {
    let mut byte = 9u8;
    for _ in 0..8 {
        unsafe {
            P = core::ptr::addr_of_mut!(byte);
            let value = (HasDrop, 0u8);
            drop(value);
        }
    }
    __miragent_observe("obs1", byte, 9, 0);
}

// 观察 2：按原题的调用形状经原始指针 drop_in_place 丢弃元组，发布的字节与指针都保持不变
#[test]
fn keep_tuple_drop_in_place_keeps_published_state() {
    let mut byte = 7u8;
    // ManuallyDrop 只是让测试结束时不再丢弃一次；丢弃的是里面的元组（指针转换到元组类型）
    let mut value = core::mem::ManuallyDrop::new((HasDrop, 0u8));
    unsafe {
        let published = core::ptr::addr_of_mut!(byte);
        P = published;
        core::ptr::drop_in_place(core::ptr::addr_of_mut!(value) as *mut (HasDrop, u8));
        let unchanged = P == published;
        __miragent_observe("obs2", (byte, unchanged), (7, true), (7, false));
    }
}

// 观察 3：单独丢弃一个零长的 HasDrop 值（不放在元组里）8 次，每次都完成，发布的字节保持不变
#[test]
fn keep_value_drop_leaves_published_byte() {
    let mut byte = 5u8;
    let mut completed = 0;
    for _ in 0..8 {
        unsafe {
            P = core::ptr::addr_of_mut!(byte);
            drop(HasDrop);
        }
        completed += 1;
    }
    __miragent_observe("obs3", (completed, byte), (8, 5), (8, 0));
}
