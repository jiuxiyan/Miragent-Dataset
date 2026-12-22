// Preservation tests for M-048.






#[test]
fn keep_boxed_sequence() {
    let mut it = Box::new(CoroutineIteratorAdapter(firstn()));
    let first = it.next();
    let second = it.next();
    __miragent_observe("obs1", (first, second), (Some(0u64), None), (Some(0u64), Some(1u64)));
}


#[test]
fn keep_stack_sequence() {
    let mut it = CoroutineIteratorAdapter(firstn());
    let first = it.next();
    let second = it.next();
    __miragent_observe("obs2", (first, second), (Some(0u64), None), (Some(1u64), None));
}


#[test]
fn keep_two_adapters_interleave() {
    let mut a = Box::new(CoroutineIteratorAdapter(firstn()));
    let mut b = Box::new(CoroutineIteratorAdapter(firstn()));
    let a1 = a.next();
    let b1 = b.next();
    let a2 = a.next();
    let b2 = b.next();
    __miragent_observe(
        "obs3",
        (a1, b1, a2, b2),
        (Some(0u64), Some(0u64), None, None),
        (Some(0u64), Some(1u64), None, None),
    );
}
