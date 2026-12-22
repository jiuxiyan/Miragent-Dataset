// Preservation tests for M-031.




#[test]
fn keep_once_per_call_and_preserved() {
    let mut first = 6;
    let mut second = -3;
    let count = std::cell::Cell::new(0);

    let pair = Newtype(&mut first, 11);
    *pair.0 += 1;
    dealloc_while_running(pair, || count.set(count.get() + 1));
    dealloc_while_running(Newtype(&mut second, -7), || count.set(count.get() + 1));
    __miragent_observe("obs1", (count.get(), first, second), (2, 7, -3), (1, 7, -3));
}


#[test]
fn keep_panic_propagates() {
    let mut value = 4;
    let unwound = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        dealloc_while_running(Newtype(&mut value, 2), || panic!("callback raised a panic"));
    }))
    .is_err();
    __miragent_observe("obs2", (unwound, value), (true, 4), (false, 4));
}
