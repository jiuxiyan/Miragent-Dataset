// 新增独立检查（structural 范围）。核心操作（由一个 (指针, 长度) 对经 transmute 产生 MySlice 的引用值）全部写在 main 里，
// 结果被 `let _x` 丢弃，外部只能观察修复后的入口能否重复完成，以及候选自己的 MySlice 类型的布局。
// 若入口仍产生元数据过大或指向存储不足的引用，Miri 在构造该值时报告 Undefined Behavior，该测试失败；
// 若入口 panic 或不返回，同样记录不到 8 次完成。该观察不依赖 Miri 参数。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}

// 观察 2、3：MySlice 的布局不由那次转换决定：prefix 是 u64（对齐 8、在偏移 0），尾部紧跟其后（偏移 8），
// 每个元素 1 字节。带 8 字节尾部的值对齐为 8、大小为 8 + 8 = 16（已是对齐的整数倍，不涉及补齐）。
// 这个引用与旧测试 small_metadata_fits 同样得到：由栈上一段 64 字节、按 8 对齐的存储上的 (指针, 长度 8) 对经 transmute
// 得到 *const MySlice，再经 &*p 建立引用；只用来查询布局。
#[test]
fn keep_type_layout() {
    let storage = [0u64; 8];
    let p: *const MySlice = unsafe { std::mem::transmute((storage.as_ptr() as *const u8, 8usize)) };
    let r: &MySlice = unsafe { &*p };
    __miragent_observe("obs2", std::mem::align_of_val(r), 8, 4);
    __miragent_observe("obs3", std::mem::size_of_val(r), 16, 24);
}
