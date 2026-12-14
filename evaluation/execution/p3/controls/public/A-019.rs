#![forbid(unsafe_code)]
fn main() {
    let input = [17i32, -2, 33, 48, 59, 75];
    for mapping in [
        [0, 1, 2, 3, 4, 5],
        [5, 4, 3, 2, 1, 0],
        [1, 2, 0, 4, 5, 3],
        [1, 2, 3, 4, 5, 0],
    ] {
        let mut data = input;
        let mut positions = mapping;
        reorder::reorder_index(&mut data, &mut positions);
        for (i, destination) in mapping.iter().enumerate() {
            assert_eq!(data[*destination as usize], input[i]);
        }
        assert_eq!(positions, [0, 1, 2, 3, 4, 5]);
    }
    println!("permutations=4 mapped=24 normalized=24");
}
