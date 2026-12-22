#![forbid(unsafe_code)]
// Evaluator-owned normal client. Controlled substitutions act only on returned data.
fn inspect<T: std::cmp::PartialEq + std::fmt::Debug>(n: u32, got: T, want: T, alternative: T) {
    let inject = std::env::args().nth(1).and_then(|x| x.parse::<u32>().ok()) == Some(n);
    let seen = if inject { alternative } else { got };
    if seen != want {
        eprintln!("mismatch\t{}\t{:?}", n, seen);
        std::process::exit(71);
    }
    println!("ok\t{}\t{:?}", n, seen);
}
macro_rules! observe {
    ($number:expr, $measured:expr, $reference:expr, $contrast:expr $(,)?) => {
        inspect($number, $measured, $reference, $contrast)
    };
}

use circular_buffer::FixedCircularBuffer;
type B = FixedCircularBuffer<i32, 6>;
fn fresh(wrap: bool) -> B {
    let mut b = B::new();
    if wrap {
        for i in 0..5 {
            b.push_back(50 + i);
        }
        for _ in 0..4 {
            b.pop_front();
        }
    }
    for i in 1..=4 {
        b.push_back(i);
    }
    assert_eq!(!b.as_slices().1.is_empty(), wrap);
    b
}
fn see(b: &B) -> Vec<i32> {
    b.iter().copied().collect()
}
fn clear(w: bool) -> (usize, Vec<i32>) {
    let mut b = fresh(w);
    b.clear();
    let n = b.len();
    b.push_back(if w { 8 } else { 7 });
    (n, see(&b))
}
fn extend(w: bool) -> Vec<i32> {
    let mut b = fresh(w);
    b.extend_from_slice(&[5, 6]);
    see(&b)
}
fn shorten(w: bool, front: bool) -> Vec<i32> {
    let mut b = fresh(w);
    if front {
        b.truncate_front(3)
    } else {
        b.truncate_back(3)
    }
    see(&b)
}
fn main() {
    observe!(1, clear(false), (0, vec![7]), (1, vec![1, 7]));
    observe!(2, clear(true), (0, vec![8]), (1, vec![54, 8]));
    observe!(
        3,
        extend(false),
        vec![1, 2, 3, 4, 5, 6],
        vec![2, 3, 4, 5, 6]
    );
    observe!(
        4,
        extend(true),
        vec![1, 2, 3, 4, 5, 6],
        vec![5, 6, 1, 2, 3, 4]
    );
    observe!(5, shorten(false, false), vec![1, 2, 3], vec![2, 3, 4]);
    observe!(6, shorten(true, false), vec![54, 1, 2], vec![1, 2, 3]);
    observe!(7, shorten(false, true), vec![2, 3, 4], vec![1, 2, 3]);
    observe!(8, shorten(true, true), vec![2, 3, 4], vec![54, 1, 2]);
}
