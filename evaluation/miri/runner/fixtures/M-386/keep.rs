// 新增独立检查（structural 范围）。核心操作（经裸指针把 U 局部变量的 4 字节表示当作 [u8; 4] 整体读出）
// 全部在 main 的 unsafe 块里完成，读出的值被丢弃，外部只能观察联合体 U 的类型布局不变量与修复后的入口
// 能否重复完成。
// U 是 #[repr(C)] 联合体，唯一的字段 (u8, u16) 占 4 字节、对齐 2：改动布局属性（如加上 packed）会改变
// 对齐或大小，观察 1、2 检出。
// 入口若仍在 padding 字节未初始化时执行整体读取，Miri 报告 UB，该次调用不会正常完成：观察 3 检出。
// 该观察不依赖检查是否开启。

// 观察 1、2：U 的类型布局不变量
#[test]
fn keep_c_layout() {
    __miragent_observe("obs1", std::mem::size_of::<U>(), 4, 3);
    __miragent_observe("obs2", std::mem::align_of::<U>(), 2, 1);
}

// 观察 3：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs3", completed, 8, 7);
}
