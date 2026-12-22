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

fn main() {
    use arenavec::{
        rc::{Arena, SliceVec},
        ArenaBacking,
    };
    use std::rc::Rc;
    let room = Arena::init_capacity(ArenaBacking::SystemAllocation, 8192).unwrap();
    let t = Rc::new(31u32);
    let mut a = SliceVec::with_capacity(room.inner(), 9);
    a.resize(5, t.clone());
    a.resize(2, t.clone());
    observe!(
        1,
        (a.len(), *a[1], Rc::strong_count(&t)),
        (2, 31, 3),
        (2, 31, 6)
    );
    let mut b = SliceVec::with_capacity(room.inner(), 7);
    let mut calls = 0;
    b.resize_with(5, || {
        calls += 1;
        calls * 3
    });
    b.resize_with(3, || {
        calls += 1;
        0
    });
    observe!(
        2,
        (calls, b.iter().copied().collect::<Vec<_>>()),
        (5, vec![3, 6, 9]),
        (7, vec![3, 6, 9])
    );
    a.truncate(1);
    observe!(
        3,
        (a.len(), *a[0], Rc::strong_count(&t)),
        (1, 31, 2),
        (1, 31, 3)
    );
}
