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
    let (mut p, mut c) = rtrb::RingBuffer::new(3);
    p.push(29u16).unwrap();
    p.push(65).unwrap();
    let x = c.pop().unwrap();
    p.push(94).unwrap();
    p.push(108).unwrap();
    let full = p.slots();
    let rem = vec![c.pop().unwrap(), c.pop().unwrap(), c.pop().unwrap()];
    observe!(
        1,
        (x, full, rem, p.slots()),
        (29, 0, vec![65, 94, 108], 3),
        (29, 0, vec![94, 65, 108], 3)
    );
}
