// 新增独立普通行为检查（M-294，direct 范围）。只用保留接口 fun1、fun2 与标准库，不写 unsafe。
// 每个测试只在合法输入上调用接口：fun1 登记一个指向存活、已初始化 u8 的独占引用之后，
// 在派生它的引用再做使它失效的访问之前调用 fun2。这些输入对原版与参考都有定义，
// 所以同一份测试在原版与参考上做双端正对照。
// 观察按测试名排序后的执行顺序登记：keep_a、keep_b、keep_c。

// 观察 1：登记后经 fun2 读取，所指位置的值不变
#[test]
fn keep_a_read_leaves_registered_slot_unchanged() {
    let mut data = [7u8, 128, 255];
    for slot in data.iter_mut() {
        fun1(slot);
        fun2();
    }
    __miragent_observe("obs1", data, [7, 128, 255], [0, 0, 0]);
}

// 观察 2：改换登记对象并重复读取，曾被登记的位置都不被改写
#[test]
fn keep_b_switching_registration_leaves_both_slots_unchanged() {
    let (mut a, mut b) = (3u8, 200);
    fun1(&mut a);
    fun2();
    fun1(&mut b);
    fun2();
    fun2();
    __miragent_observe("obs2", (a, b), (3, 200), (3, 0));
}

// 观察 3：先经引用写入、再登记、再读取，位置保持写入后的值
#[test]
fn keep_c_write_before_registration_keeps_written_value() {
    let mut val = 5;
    {
        let r = &mut val;
        *r = 9;
        fun1(r);
        fun2();
    }
    __miragent_observe("obs3", val, 9, 5);
}
