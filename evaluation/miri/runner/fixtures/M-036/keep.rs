// Preservation tests for M-036.





#[test]
fn keep_accepts_aliasing_pair() {
    let value = 42i32;
    let shared = &value;
    foo((shared, shared));
    __miragent_observe("obs1", (value, *shared), (42, 42), (43, 42));
}


#[test]
fn keep_accepts_equal_values() {
    let (a, b) = (5i32, 5i32);
    foo((&a, &b));
    __miragent_observe("obs2", (a, b), (5, 5), (5, 6));
}
