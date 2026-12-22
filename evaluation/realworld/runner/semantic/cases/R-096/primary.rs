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
    use linked_hash_map::LinkedHashMap;
    use std::rc::Rc;
    let a = LinkedHashMap::<u32, u32>::new();
    observe!(
        1,
        (a.len(), a.front().is_none(), a.iter().count()),
        (0, true, 0),
        (1, false, 1)
    );
    let ticket = Rc::new(53);
    let mut b = LinkedHashMap::new();
    b.insert(1, ticket.clone());
    b.insert(3, ticket.clone());
    let peak = Rc::strong_count(&ticket);
    b.clear();
    observe!(
        2,
        (peak, Rc::strong_count(&ticket), b.len()),
        (3, 1, 0),
        (3, 2, 0)
    );
    let mut c = LinkedHashMap::new();
    c.insert(9, 11);
    c.insert(3, 19);
    let old = c.insert(9, 27);
    let order: Vec<_> = c.into_iter().collect();
    observe!(
        3,
        (old, order),
        (Some(11), vec![(3, 19), (9, 27)]),
        (Some(11), vec![(9, 27), (3, 19)])
    );
}
