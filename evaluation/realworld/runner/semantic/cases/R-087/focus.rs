#![deny(unsafe_code)]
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

use linked_list_allocator::Heap;
use std::alloc::Layout;
#[repr(align(64))]
struct Space([u8; 4096]);
#[allow(unsafe_code)]
fn accounting() -> ((usize, usize, usize), (usize, usize, bool, bool)) {
    let block = Box::leak(Box::new(Space([0; 4096])));
    let start = block.0.as_mut_ptr();
    // SAFETY: this process reserves one permanent aligned block. Only the heap owns it after this point.
    // Its initial extent and the strictly contiguous subsequent additions use 1728 of 4096 bytes.
    let mut h = unsafe { Heap::new(start, 1024) };
    let capacity = h.size();
    unsafe { h.extend(512) };
    let state = (capacity, h.size(), h.free());
    h.allocate_first_fit(Layout::from_size_align(64, 16).unwrap())
        .unwrap();
    let used = h.used();
    let available = h.free();
    // SAFETY: both increments lie inside the same leaked allocation and are multiples of 64.
    unsafe {
        h.extend(64);
        h.extend(128);
    }
    (
        state,
        (
            h.size(),
            h.used(),
            h.free() == available + 192,
            h.used() == used,
        ),
    )
}
fn main() {
    let (a, b) = accounting();
    observe!(1, a, (1024, 1536, 1536), (1024, 1024, 1024));
    observe!(2, b, (1728, 64, true, true), (1536, 64, false, true));
}
