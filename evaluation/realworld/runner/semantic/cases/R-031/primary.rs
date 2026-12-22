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
    let mut t = i_tree::tree::Tree::<i32>::new(0, 18);
    for x in [24, 15, 42, 35, 28, 11] {
        t.insert(x);
    }
    let j = t.find_index(28);
    observe!(1, (t.node(j).value, t.find(14)), (28, None), (35, None));
    t.mut_node(j).value = 29;
    t.delete(&15);
    let mut values = Vec::new();
    t.fill_ordered_list(&mut values);
    observe!(
        2,
        (values, t.find(29)),
        (vec![11, 24, 29, 35, 42], Some(29)),
        (vec![11, 24, 29, 42], Some(29))
    );
}
