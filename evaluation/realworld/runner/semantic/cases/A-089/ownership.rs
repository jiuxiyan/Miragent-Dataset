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
    use array_init_cursor::Cursor;
    use std::{mem::MaybeUninit, rc::Rc};
    let first = Rc::new(19);
    let last = Rc::new(32);
    let mut values: [MaybeUninit<Rc<i32>>; 4] = std::array::from_fn(|_| MaybeUninit::uninit());
    let cur = Cursor::new(&mut values);
    let remaining = cur.write::<2, 2>([first.clone(), first.clone()]);
    let step = (Rc::strong_count(&first), Rc::strong_count(&last));
    let (a, b) = remaining.split::<1, 1>();
    b.finish([last.clone()]);
    a.finish([first.clone()]);
    let owners = (Rc::strong_count(&first), Rc::strong_count(&last));
    observe!(
        1,
        (step, owners, values.len()),
        ((3, 1), (4, 2), 4),
        ((3, 1), (3, 2), 4)
    );
}
