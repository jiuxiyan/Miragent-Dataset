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
        future::{ready, Future},
        task::{Context, Poll, Waker},
    };
    let mut set = unicycle::FuturesUnordered::new();
    for k in [5u32, 31, 9] {
        set.push(ready(k));
    }
    let mut result = vec![];
    let mut exhausted = false;
    let mut cx = Context::from_waker(Waker::noop());
    for _ in 0..9 {
        let mut f = Box::pin(set.next());
        match f.as_mut().poll(&mut cx) {
            Poll::Ready(Some(v)) => result.push(v),
            Poll::Ready(None) => {
                exhausted = true;
                break;
            }
            Poll::Pending => (),
        }
    }
    result.sort_unstable();
    observe!(
        1,
        (result, exhausted),
        (vec![5, 9, 31], true),
        (vec![5, 31], false)
    );
}
