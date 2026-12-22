// 新增独立普通行为检查（M-040）。三个测试都只在调用线程上顺序调用 thread_1 与 thread_2，
// 指针按 main 的方式用 addr_of_mut! 取得：原版的两个函数在单线程顺序调用下有定义，
// 因此原版与参考可以双端运行。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：thread_2 经指向 x 的裸指针写入 5
#[test]
fn keep_store_through_addr_of_mut_pointer() {
    let mut x = 9;
    thread_2(SendPtr(std::ptr::addr_of_mut!(x)));
    __miragent_observe("obs1", x, 5, 9);
}

// 观察 2：thread_1 只形成可变引用，不改变所指的值
#[test]
fn keep_thread_1_preserves_pointee() {
    let mut x = 134;
    thread_1(SendPtr(std::ptr::addr_of_mut!(x)));
    __miragent_observe("obs2", x, 134, 5);
}

// 观察 3：同一指针先 thread_1 后 thread_2，写入仍然落在所指位置
#[test]
fn keep_write_after_thread_1_same_pointer() {
    let mut x = 200;
    let p = SendPtr(std::ptr::addr_of_mut!(x));
    thread_1(p);
    thread_2(p);
    __miragent_observe("obs3", x, 5, 205);
}
