// Preservation tests for M-043.






#[test]
fn keep_independent_pointer_writes_other_cell() {
    let other = Cell::new(77);
    let result = helper(Box::new(Cell::new(9)), &other);
    __miragent_observe("obs1", result, 10, 20);
    __miragent_observe("obs2", other.get(), 20, 77);
}


#[test]
fn keep_result_is_independent_of_initial_values() {
    let mut results = [0u8; 3];
    let mut others = [0u8; 3];
    for (i, (initial, other_initial)) in [(0u8, 255u8), (255, 0), (25, 25)].into_iter().enumerate() {
        let other = Cell::new(other_initial);
        results[i] = helper(Box::new(Cell::new(initial)), &other);
        others[i] = other.get();
    }
    __miragent_observe("obs3", results, [10, 10, 10], [20, 20, 20]);
    __miragent_observe("obs4", others, [20, 20, 20], [255, 0, 25]);
}
