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
    use linked_list_allocator::Heap;
    use std::{alloc::Layout, mem::MaybeUninit};
    let h = Heap::empty();
    observe!(1, (h.size(), h.used()), (0, 0), (16, 0));
    let page = Box::leak(Box::new([MaybeUninit::<u8>::uninit(); 1024]));
    let mut pool = Heap::from_slice(page);
    let initial = pool.size();
    observe!(
        2,
        (
            initial <= 1024,
            initial >= 960,
            pool.free() == initial,
            pool.used()
        ),
        (true, true, true, 0),
        (true, false, false, 1)
    );
    let a = pool
        .allocate_first_fit(Layout::from_size_align(32, 8).unwrap())
        .unwrap();
    let t = pool.used();
    let b = pool
        .allocate_first_fit(Layout::from_size_align(40, 8).unwrap())
        .unwrap();
    observe!(
        3,
        (
            a != b,
            t >= 32,
            pool.used() >= t + 40,
            pool.free() + pool.used() == initial
        ),
        (true, true, true, true),
        (true, true, true, false)
    );
}
