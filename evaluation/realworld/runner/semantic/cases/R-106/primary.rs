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
    use arenavec::{
        rc::{Arena, Slice},
        ArenaBacking,
    };
    let a = Arena::init_capacity(ArenaBacking::SystemAllocation, 8192).unwrap();
    let mut cells = Slice::<u32>::new(a.inner(), 7);
    cells[3] = 481;
    observe!(
        1,
        (cells.len(), cells[2], cells[3], cells[4]),
        (7, 0, 481, 0),
        (7, 481, 481, 0)
    );
}
