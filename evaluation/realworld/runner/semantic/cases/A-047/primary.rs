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
    let mut table = slab::Slab::<i32>::with_capacity(6);
    let a = table.insert(2);
    let b = table.insert(6);
    let c = table.insert(9);
    let [left, right] = table.get_disjoint_mut([c, a]).unwrap();
    *left += 12;
    *right -= 1;
    observe!(1, (table[a], table[b], table[c]), (1, 6, 21), (14, 6, 8));
}
