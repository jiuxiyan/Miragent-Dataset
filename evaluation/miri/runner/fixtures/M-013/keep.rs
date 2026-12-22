// Preservation tests for M-013.





#[test]
fn keep_adjacent_elements_are_independent() {
    let mut a = [5, 6];
    let (head, tail) = a.split_at_mut(1);
    safe(&mut head[0], &tail[0]);
    __miragent_observe("obs1", a, [1, 6], [5, 6]);
}


#[test]
fn keep_same_array_elements_are_independent() {
    let mut a = [5, 6, 7];
    let (head, tail) = a.split_at_mut(1);
    safe(&mut head[0], &tail[1]);
    __miragent_observe("obs2", a, [1, 6, 7], [5, 6, 7]);
}


#[test]
fn keep_separate_locals_write_and_preserve() {
    let mut x = 201;
    let y = -7;
    safe(&mut x, &y);
    __miragent_observe("obs3", (x, y), (1, -7), (202, -7));
}
