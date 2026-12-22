// Preservation tests for M-011.





#[test]
fn keep_adjacent_places_in_one_allocation() {
    let mut data = [7, 8, 9, 10];

    let (head, tail) = data.split_at_mut(2);
    safe(&mut head[1], &mut tail[0]);
    __miragent_observe("obs1", data, [7, 1, 2, 10], [7, 2, 1, 10]);
}

struct Pair {
    first: i32,
    second: i32,
}


#[test]
fn keep_distinct_fields_of_one_struct() {
    let mut pair = Pair { first: -5, second: 6 };
    safe(&mut pair.first, &mut pair.second);
    __miragent_observe("obs2", (pair.first, pair.second), (1, 2), (-5, 6));
}


#[test]
fn keep_repeated_calls_on_same_places() {
    let mut left = 100;
    let mut right = -100;
    safe(&mut left, &mut right);
    left = 40;
    right = -9;
    safe(&mut left, &mut right);
    __miragent_observe("obs3", (left, right), (1, 2), (40, -9));
}
