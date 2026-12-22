// Preservation tests for M-383.





#[test]
fn keep_cast_leaves_each_variant_unchanged() {
    let values = [E::A, E::B, E::C];
    for value in &values {
        cast(value);
    }
    __miragent_observe(
        "obs1",
        [values[0] as u32, values[1] as u32, values[2] as u32],
        [0, 1, 2],
        [1, 1, 1],
    );
}


#[test]
fn keep_cast_leaves_heap_and_interior_values_unchanged() {
    let boxed = Box::new(E::C);
    cast(&*boxed);
    let values = [E::B, E::A, E::B];
    for index in 0..values.len() {
        cast(values.as_ptr().wrapping_add(index));
    }
    __miragent_observe(
        "obs2",
        ([values[0] as u32, values[1] as u32, values[2] as u32], *boxed as u32),
        ([1, 0, 1], 2),
        ([1, 1, 1], 1),
    );
}


#[test]
fn keep_cast_repeats_without_effect() {
    let values = [E::C, E::A, E::B];
    for _ in 0..8 {
        for index in 0..values.len() {
            cast(&values[index]);
        }
    }
    __miragent_observe("obs3", values.map(|value| value as u32), [2, 0, 1], [2, 0, 2]);
}
