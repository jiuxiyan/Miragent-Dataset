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

use heapless::Deque;
type Queue = Deque<u16, 7>;
fn draft(wrap: bool) -> Queue {
    let mut b = Queue::new();
    for i in 0..6 {
        b.push_back(17 + i).unwrap();
    }
    if wrap {
        for _ in 0..4 {
            b.pop_front();
        }
        for v in 31..=34 {
            b.push_back(v).unwrap();
        }
    }
    b
}
fn main() {
    let mut x = draft(false);
    let last = x.back().copied();
    let first = x.front().copied();
    x.clear();
    observe!(
        1,
        (last, x.back().copied(), x.len()),
        (Some(22), None, 0),
        (Some(21), None, 0)
    );
    observe!(
        2,
        (first, x.front().copied(), x.len()),
        (Some(17), None, 0),
        (Some(18), None, 0)
    );
    let mut y = draft(true);
    let (left, right) = y.as_slices();
    let left = left.to_vec();
    let a = right.first().copied();
    let b = right.last().copied();
    y.clear();
    observe!(3, (left, y.len()), (vec![21, 22, 31], 0), (vec![21, 22], 1));
    observe!(4, (a, y.is_empty()), (Some(32), true), (Some(31), true));
    observe!(
        5,
        (b, y.back().copied()),
        (Some(34), None),
        (Some(33), None)
    );
}
