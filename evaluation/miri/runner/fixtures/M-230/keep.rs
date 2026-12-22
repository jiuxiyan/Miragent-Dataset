// Preservation tests for M-230.





#[test]
fn keep_adjacent_halves_of_one_array() {
    let mut data = [1, 2, 3, 4, 5, 6, 7, 8];
    let (left, right) = data.split_at_mut(4);
    self_copy(left.as_mut_ptr() as *mut [i32; 4], right.as_mut_ptr() as *mut [i32; 4]);
    __miragent_observe("obs1", data, [5, 6, 7, 8, 5, 6, 7, 8], [5, 6, 7, 8, 1, 2, 3, 4]);
}


#[test]
fn keep_copy_leaves_source_untouched() {
    let mut source = [i32::MIN, -1, 0, i32::MAX];
    let mut dest = [9, 8, 7, 6];
    self_copy(&mut dest, &mut source);
    __miragent_observe(
        "obs2",
        (dest, source),
        ([i32::MIN, -1, 0, i32::MAX], [i32::MIN, -1, 0, i32::MAX]),
        ([i32::MIN, -1, 0, i32::MAX], [9, 8, 7, 6]),
    );
}


#[test]
fn keep_same_source_into_two_destinations() {
    let mut source = [3, 1, 4, 1];
    let mut first = [0; 4];
    let mut second = [0; 4];
    self_copy(&mut first, &mut source);
    self_copy(&mut second, &mut source);
    __miragent_observe(
        "obs3",
        (first, second),
        ([3, 1, 4, 1], [3, 1, 4, 1]),
        ([3, 1, 4, 1], [0, 0, 0, 0]),
    );
}
