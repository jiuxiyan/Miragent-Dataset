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
    use array_queue::ArrayQueue;
    let mut q = ArrayQueue::<[i32; 8]>::new();
    q.push_back(&16).unwrap();
    q.push_back(&32).unwrap();
    let mut twin = q.clone();
    q.push_back(&48).unwrap();
    observe!(
        1,
        (twin.pop_front(), twin.pop_front(), twin.len(), q.len()),
        (Some(16), Some(32), 0, 3),
        (Some(16), Some(48), 1, 3)
    );
    let mut a = ArrayQueue::<[u8; 8]>::new();
    let mut b = ArrayQueue::<[u8; 8]>::new();
    a.push_back(&33).unwrap();
    b.push_front(&47).unwrap();
    b.push_back(&59).unwrap();
    std::mem::swap(&mut a, &mut b);
    observe!(
        2,
        (a.len(), a.pop_front(), a.pop_front(), b.pop_front()),
        (2, Some(47), Some(59), Some(33)),
        (1, Some(47), None, Some(33))
    );
}
