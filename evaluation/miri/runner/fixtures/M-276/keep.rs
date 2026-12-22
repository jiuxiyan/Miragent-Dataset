// 新增独立检查（direct 范围）。保持项只经保留接口 Thing 与 inner 观察，不调用 main：
// 原题的 inner 只有 let _ = t.sli.as_mut_ptr(); 一句，取得的指针不被使用，对任何存活的切片
// （含空切片）都有定义且不改变 t.sli，所以同一份测试可以在原版与参考上各跑三次做双端正对照。
// 预期由接口契约推出：调用后切片内容、t.sli 的长度与所指存储都不变。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3、obs4。

// 观察 1：未排序且带负数的三元素切片，调用后内容不变
#[test]
fn keep_a_inner_preserves_slice() {
    let mut data = [3, -1, 4];
    let mut t = Thing { sli: &mut data };
    inner(&mut t);
    __miragent_observe("obs1", data, [3, -1, 4], [0, -1, 4]);
}

// 观察 2：调用后 t.sli 的长度不变，仍指向调用前的存储
#[test]
fn keep_b_inner_keeps_slice_extent() {
    let mut data = [5, 9];
    let mut t = Thing { sli: &mut data };
    let before = (t.sli.len(), t.sli.as_ptr() as usize);
    inner(&mut t);
    let after = (t.sli.len(), t.sli.as_ptr() as usize);
    __miragent_observe("obs2", (after.0, after.1 == before.1), (2, true), (1, true));
}

// 观察 3、4：边界——空切片与单元素切片上调用正常返回，长度与内容不变
#[test]
fn keep_c_inner_on_empty_and_single() {
    let mut empty: [i32; 0] = [];
    let mut t = Thing { sli: &mut empty };
    inner(&mut t);
    __miragent_observe("obs3", t.sli.len(), 0, 1);
    let mut one = [7];
    let mut t = Thing { sli: &mut one };
    inner(&mut t);
    __miragent_observe("obs4", one, [7], [0]);
}
