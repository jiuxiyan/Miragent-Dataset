// 新增独立普通行为检查（direct 范围，M-125）。
// 原版只在“调用 docall / callee / startpanic 并捕获 panic、不读取展开后的 out”这一部分有定义，
// 所以这里只观察 panic 的传播；out 在展开之后“值不变且全部有定义”的后置状态由继承的旧测试
// 在候选端观察。观察顺序按测试名排序后的执行顺序登记：obs1（callee）、obs2（docall）、obs3（startpanic）。

// catch_unwind 返回的载荷：按 panic! 文档的约定，普通 panic! 的载荷是 &str 或 String 之一；
// 取出其中的文本，不是字符串载荷时返回 None。
fn panic_message(payload: &(dyn std::any::Any + Send)) -> Option<&str> {
    payload
        .downcast_ref::<&str>()
        .copied()
        .or_else(|| payload.downcast_ref::<String>().map(String::as_str))
}

// 观察 1：callee 每次调用都展开，不返回值；载荷是普通 panic! 的字符串载荷
#[test]
fn keep_callee_panics_without_returning() {
    let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(callee));
    let message = result.as_ref().err().and_then(|p| panic_message(&**p));
    __miragent_observe("obs1", (result.is_err(), message.is_some()), (true, true), (false, false));
}

// 观察 2：docall 把 callee 的 panic 原样传播出去（与直接调用 callee 捕获到的是同一个 panic）
#[test]
fn keep_docall_propagates_callee_panic() {
    let mut out = S(5, [9; 128]);
    let direct = std::panic::catch_unwind(std::panic::AssertUnwindSafe(callee));
    let via_docall = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| docall(&mut out)));
    let direct_message = direct.as_ref().err().and_then(|p| panic_message(&**p));
    let via_message = via_docall.as_ref().err().and_then(|p| panic_message(&**p));
    let same = match (direct_message, via_message) {
        (Some(a), Some(b)) => Some(a == b),
        _ => None,
    };
    // 这里不读取 out：原版在展开之后 out 是未初始化的。
    __miragent_observe("obs2", (via_docall.is_err(), same), (true, Some(true)), (false, None));
}

// 观察 3：startpanic 每次调用都 panic
#[test]
fn keep_startpanic_panics() {
    let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(startpanic));
    __miragent_observe("obs3", result.is_err(), true, false);
}
