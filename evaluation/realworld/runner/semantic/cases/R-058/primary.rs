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
    use thread_local::ThreadLocal;
    let mut state = ThreadLocal::<usize>::new();
    let start = *state.get_or(|| 73);
    let same = *state.get_or(|| 94);
    let registered = state.iter_mut().map(|v| *v).collect::<Vec<_>>();
    state.clear();
    observe!(
        1,
        (start, same, registered, state.get().copied()),
        (73, 73, vec![73], None),
        (73, 94, vec![94], Some(94))
    );
}
