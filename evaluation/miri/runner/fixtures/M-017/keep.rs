// Preservation tests for M-017.



#[test]
fn keep_entry_shape_split_and_write() {
    let mut array = [1, 2, 3, 4];
    let (a, b) = safe::split_at_mut(&mut array, 2);
    a[1] = 5;
    b[1] = 6;
    __miragent_observe("obs3", array, [1, 5, 3, 6], [5, 1, 3, 6]);
}


#[test]
fn keep_lengths_and_contents() {
    let mut data = [1u8, 2, 3, 4];
    let (left, right) = safe::split_at_mut(&mut data, 2);
    __miragent_observe(
        "obs2",
        (left.len(), right.len(), &left[..], &right[..]),
        (2, 2, &[1u8, 2][..], &[3u8, 4][..]),
        (2, 2, &[1u8, 2, 3][..], &[3u8, 4][..]),
    );
}


#[test]
fn keep_writes_through_both_halves() {
    let mut data = [2, 3, 5, 7, 11, 13];
    let (left, right) = safe::split_at_mut(&mut data, 3);
    left[2] = 17;
    right[0] = 19;
    __miragent_observe("obs1", data, [2, 3, 17, 19, 11, 13], [2, 3, 19, 17, 11, 13]);
}
