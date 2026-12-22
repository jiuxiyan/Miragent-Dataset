// 新增独立检查（direct 范围）。byte_with_provenance 对合法的 frag_idx 返回一个已初始化的字节，
// 其整数值等于 val：与来源指针的类型、地址无关，与片段下标无关。
// 保持项只用原题就有的接口 byte_with_provenance，输入都在合法域内（frag_idx < size_of::<*const ()>()），
// 原版在该接口上同样有定义，所以同一份测试在原版与参考上双端运行。
// 不调用 main：原版 main 总是读到未初始化的堆字节，不能作为正对照。

// 观察 1：全部 256 个字节值在首、末两个片段上都等于 val
#[test]
fn keep_all_values_at_both_end_fragments() {
    let source = 0u16;
    let last = std::mem::size_of::<*const ()>() - 1;
    let mut matched = 0usize;
    for val in 0..=255u8 {
        let first = unsafe { byte_with_provenance(val, &source, 0).assume_init() };
        let end = unsafe { byte_with_provenance(val, &source, last).assume_init() };
        if first == val && end == val {
            matched += 1;
        }
    }
    __miragent_observe("obs1", matched, 256, 255);
}

// 观察 2：同一个值（0xa5）的全部片段，来源类型与值都不同于继承检查所用的
#[test]
fn keep_every_fragment_of_one_value() {
    let source = 7i32;
    let mut fragments = [0u8; std::mem::size_of::<*const ()>()];
    for (idx, slot) in fragments.iter_mut().enumerate() {
        *slot = unsafe { byte_with_provenance(0xa5, &source, idx).assume_init() };
    }
    __miragent_observe("obs2", fragments, [0xa5u8; 8], [0xa5, 0xa5, 0xa5, 0xa5, 0xa5, 0xa5, 0xa5, 0]);
}

// 观察 3：最高位为 1 的值保留全部位，不被符号扩展或截断
#[test]
fn keep_high_bit_values_keep_their_bits() {
    let source = 0u64;
    let first = unsafe { byte_with_provenance(0x80, &source, 3).assume_init() };
    let second = unsafe { byte_with_provenance(0xfe, &source, 1).assume_init() };
    let third = unsafe { byte_with_provenance(0xc3, &source, 6).assume_init() };
    __miragent_observe("obs3", (first, second, third), (0x80, 0xfe, 0xc3), (0xff, 0xff, 0xff));
}
