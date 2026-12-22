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
    use std::{
        future::Future,
        task::{Context, Poll, Waker},
    };
    use tokio::sync::Barrier;
    let b = Barrier::new(2);
    let mut cx = Context::from_waker(Waker::noop());
    let mut x = Box::pin(b.wait());
    let mut y = Box::pin(b.wait());
    let waiting = x.as_mut().poll(&mut cx).is_pending();
    let second = match y.as_mut().poll(&mut cx) {
        Poll::Ready(t) => Some(t.is_leader()),
        _ => None,
    };
    let first = match x.as_mut().poll(&mut cx) {
        Poll::Ready(t) => Some(t.is_leader()),
        _ => None,
    };
    let leaders = [first, second].iter().filter(|x| **x == Some(true)).count();
    observe!(
        1,
        (waiting, first.is_some(), second.is_some(), leaders),
        (true, true, true, 1),
        (true, true, true, 2)
    );
}
