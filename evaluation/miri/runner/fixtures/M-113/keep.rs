// Preservation tests for M-113.






fn panic_message(payload: &(dyn std::any::Any + Send)) -> Option<&str> {
    payload
        .downcast_ref::<&str>()
        .copied()
        .or_else(|| payload.downcast_ref::<String>().map(String::as_str))
}


#[test]
fn keep_callee_panics_without_returning() {
    let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(callee));
    let message = result.as_ref().err().and_then(|p| panic_message(&**p));
    __miragent_observe("obs1", (result.is_err(), message.is_some()), (true, true), (false, false));
}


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

    __miragent_observe("obs2", (via_docall.is_err(), same), (true, Some(true)), (false, None));
}


#[test]
fn keep_startpanic_panics() {
    let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(startpanic));
    __miragent_observe("obs3", result.is_err(), true, false);
}
