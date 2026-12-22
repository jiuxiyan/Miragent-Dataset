// Preservation tests for M-340.








#[test]
fn keep_a_sum_at_upper_boundary() {
    let mut near = Foo(u64::MAX - 2);
    let up = near.add(1);
    let mut top = Foo(u64::MAX - 1);
    let same = top.add(0);
    __miragent_observe("obs1", (up, same), (u64::MAX - 1, u64::MAX - 1), (u64::MAX, u64::MAX - 1));
}


#[test]
fn keep_b_sum_keeps_upper_bits() {
    let mut value = Foo(1 << 40);
    let wide = Foo::add(&mut value, 1 << 33);
    __miragent_observe("obs2", wide, (1 << 40) + (1 << 33), 0);
}


#[test]
fn keep_c_receiver_preserved_across_calls() {
    let mut value = Foo(3);
    let mut results = [0u64; 3];
    for (i, n) in [0u64, 1, u64::MAX - 4].iter().enumerate() {
        results[i] = value.add(*n);
    }
    __miragent_observe("obs3", (value.0, results), (3, [3, 4, u64::MAX - 1]), (0, [3, 4, u64::MAX - 1]));
}
