// 新增独立检查（direct 范围）。只使用保留接口 fill、evil 与 static mut LEAK，不调用 main：
// main 在原版里有未定义行为，而保持项要在原版与参考上双端运行。
// 读取 static mut LEAK 必须写 unsafe，这是使用该保留接口的唯一方式；除此之外没有 unsafe。
// 契约：被登记的 i32 仍然存活期间，fill 把它的地址暴露在 LEAK 里，
// evil 只构造引用，不改变被登记的值，也不改变 LEAK 里登记的地址。

// 观察 1、2：登记之后连续两次 evil() 都不改变被登记的值，登记也不被消费
#[test]
fn keep_evil_keeps_value_and_registration() {
    let mut x = i32::MIN;
    fill(&mut x);
    let address = &mut x as *mut i32 as usize;
    evil();
    __miragent_observe("obs1", (x, unsafe { LEAK } == address), (i32::MIN, true), (0, true));
    evil();
    __miragent_observe("obs2", (x, unsafe { LEAK } == address), (i32::MIN, true), (i32::MIN, false));
}

// 观察 3：最近一次登记生效，evil() 之后两个值与登记的地址都不变
#[test]
fn keep_latest_registration_survives_evil() {
    let (mut a, mut b) = (i32::MAX, -7);
    fill(&mut a);
    fill(&mut b);
    let address = &mut b as *mut i32 as usize;
    evil();
    __miragent_observe("obs3", (a, b, unsafe { LEAK } == address), (i32::MAX, -7, true), (i32::MAX, 0, true));
}
