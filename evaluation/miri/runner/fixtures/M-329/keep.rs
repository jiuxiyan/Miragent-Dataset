// 保持项（direct 范围）：`access_after_sub_1` 在合法输入上的写入结果，以及它对 `orig_ptr`
// 所指位置只读不写。合法输入：x 指向一个两字节数组的第二个字节（前一个字节可写），
// orig_ptr 指向另一处存活的 u8。原版的函数体与参考相同，在这些输入上有定义。

// 观察 1、2：写入的是 x 前一个字节，x 所指字节与 orig_ptr 所指位置都不变
#[test]
fn keep_a_writes_the_byte_before_x() {
    let mut data = [5u8, 9];
    let mut orig = 3u8;
    unsafe { access_after_sub_1(&mut data[1], &mut orig) };
    __miragent_observe("obs1", data, [42, 9], [9, 42]);
    __miragent_observe("obs2", orig, 3, 42);
}

// 观察 3、4：x 所在字节与读到的字节换一组初值，结果相同，orig_ptr 所指位置保持原值
#[test]
fn keep_b_keeps_x_and_the_read_location() {
    let mut data = [0u8, 255];
    let mut orig = 7u8;
    unsafe { access_after_sub_1(&mut data[1], &mut orig) };
    __miragent_observe("obs3", data, [42, 255], [42, 0]);
    __miragent_observe("obs4", orig, 7, 0);
}
