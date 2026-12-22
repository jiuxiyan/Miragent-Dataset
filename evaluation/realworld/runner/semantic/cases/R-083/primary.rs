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
    use std::rc::Rc;
    use thin_vec::ThinVec;
    let mut a = ThinVec::<i16>::new();
    for x in [14, -3, 8, 32] {
        a.push(x);
    }
    let mut iter = a.into_iter();
    let head = iter.next();
    observe!(
        1,
        (head, iter.collect::<Vec<_>>()),
        (Some(14), vec![-3, 8, 32]),
        (Some(-3), vec![8, 32])
    );
    let marker = Rc::new("north");
    let mut b = ThinVec::<Rc<&str>>::new();
    b.push(marker.clone());
    b.clear();
    let after = Rc::strong_count(&marker);
    for _ in 0..4 {
        b.push(marker.clone());
    }
    let mut rest = b.into_iter();
    drop(rest.next());
    drop(rest);
    observe!(2, (after, Rc::strong_count(&marker)), (1, 1), (1, 3));
}
