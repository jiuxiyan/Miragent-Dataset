#![forbid(unsafe_code)]
fn main() {
    for positions in [
        vec![3u32, 0, 2, 1],
        vec![6, 4, 1, 3, 2, 0, 5],
        vec![2, 0, 1],
    ] {
        let n = positions.len();
        let original: Vec<_> = (0..n).map(|x| ((x * 7 + 3) % 3) as i32).collect();
        let mut inverse = vec![0u32; n];
        let mut expected = vec![0; n];
        for i in 0..n {
            inverse[positions[i] as usize] = i as u32;
            expected[positions[i] as usize] = original[i];
        }
        let mut result = original.clone();
        let mut forward = positions;
        let identity: Vec<u32> = (0..n as u32).collect();
        reorder::reorder_index(&mut result, &mut forward);
        assert_eq!(result, expected);
        assert_eq!(forward, identity);
        reorder::reorder_index(&mut result, &mut inverse);
        assert_eq!(result, original);
        assert_eq!(inverse, identity);
    }
    println!("pass");
}
