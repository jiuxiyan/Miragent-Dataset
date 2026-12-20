//! Supplementary check for reorder's permutation and inverse-mapping conventions.
//!
//! Maintainer input, not an original test. `swap_index` turns destination indices into the
//! inverse permutation: slot `a` receives the position of value `a`. `reorder_index` moves every
//! value to its destination and leaves the identity permutation behind. A slot that no item
//! claims holds `u32::MAX`. That marker is a placeholder, never a valid index: using it as one
//! stops with a panic, not with an out-of-bounds access.
#![forbid(unsafe_code)]
use reorder::{reorder_index, reorder_index_aux, reorder_index_aux_vec, swap_index};

fn lcg(state: &mut u64) -> u32 {
    *state = state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    (*state >> 33) as u32
}

/// A random permutation of `0..n`.
fn permutation(n: usize, state: &mut u64) -> Vec<u32> {
    let mut p: Vec<u32> = (0..n as u32).collect();
    for i in (1..n).rev() {
        p.swap(i, lcg(state) as usize % (i + 1));
    }
    p
}

/// Reports a length that need not match the number of items it yields.
struct Claimed<I> {
    inner: I,
    len: usize,
}

impl<I: Iterator<Item = u32>> Iterator for Claimed<I> {
    type Item = u32;
    fn next(&mut self) -> Option<u32> {
        self.inner.next()
    }
    fn size_hint(&self) -> (usize, Option<usize>) {
        (self.len, Some(self.len))
    }
}

impl<I: Iterator<Item = u32>> ExactSizeIterator for Claimed<I> {
    fn len(&self) -> usize {
        self.len
    }
}

static FAILED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

fn ok(label: &str, good: bool, detail: &str) {
    if !good {
        FAILED.store(true, std::sync::atomic::Ordering::SeqCst);
    }
    println!("{} {}{}", if good { "ok" } else { "FAIL" }, label, detail);
}

/// Runs `f`, expecting a panic; its message is printed as a note.
fn panics(label: &str, f: impl FnOnce()) -> bool {
    let prev = std::panic::take_hook();
    std::panic::set_hook(Box::new(|_| {}));
    let caught = std::panic::catch_unwind(std::panic::AssertUnwindSafe(f));
    std::panic::set_hook(prev);
    match caught {
        Err(e) => {
            let msg = e.downcast_ref::<String>().cloned().or_else(|| e.downcast_ref::<&str>().map(|s| s.to_string())).unwrap_or_default();
            println!("   note {} panics: {}", label, msg);
            true
        }
        Ok(()) => false,
    }
}

fn main() {
    let mut rng = 42u64;
    let n = if cfg!(miri) { 400 } else { 4000 };
    let mut good;

    // Legal use: inverse permutation and reorder.
    good = swap_index(0..7u32).iter().enumerate().all(|(i, v)| i as u32 == *v);
    ok("L1 identity", good, "");
    let p = permutation(n, &mut rng);
    let inverse = swap_index(p.iter().copied());
    good = inverse.len() == n && (0..n).all(|i| inverse[p[i] as usize] == i as u32) && !inverse.contains(&u32::MAX);
    ok("L2 inverse of a permutation", good, &format!(" n={n}"));
    let values: Vec<u32> = (0..n as u32).map(|v| 3 * v + 1).collect();
    let mut moved = values.clone();
    let mut index = p.clone();
    reorder_index(&mut moved, &mut index);
    good = (0..n).all(|i| moved[p[i] as usize] == values[i]) && index.iter().enumerate().all(|(i, v)| i as u32 == *v);
    ok("L3 reorder moves each value to its destination", good, "");
    reorder_index(&mut moved, &mut inverse.clone());
    good = moved == values;
    ok("L4 reorder by the inverse restores the order", good, "");
    let mut a1 = values.clone();
    let mut a2 = p.clone();
    reorder_index_aux(&mut a1, &mut a2);
    let mut p3 = p.clone();
    let a3 = reorder_index_aux_vec(values.clone(), &mut p3);
    let mut reference = values.clone();
    reorder_index(&mut reference, &mut p.clone());
    good = a1 == reference && a3 == reference && a2 == index && p3 == index && p != index;
    ok("L5 aux and aux_vec agree with reorder_index", good, "");
    let mut round = true;
    for m in 1..=40usize {
        let mut q = permutation(m, &mut rng);
        let mut buffer: Vec<u32> = (0..m as u32).map(|v| v * 11).collect();
        let mut inv = swap_index(q.iter().copied());
        reorder_index(&mut buffer, &mut q);
        reorder_index(&mut buffer, &mut inv);
        round &= buffer == (0..m as u32).map(|v| v * 11).collect::<Vec<_>>();
    }
    ok("L6 round trip for every size up to 40", round, "");

    // Missing slots hold the marker.
    let short = swap_index(Claimed { inner: std::iter::once(0u32), len: 4 });
    good = short == vec![0, u32::MAX, u32::MAX, u32::MAX];
    ok("M1 fewer items than the claimed length", good, &format!(" {short:?}"));
    let long = swap_index(Claimed { inner: [3u32, 1, 0].iter().copied(), len: 1 });
    good = long == vec![2, 1, u32::MAX, 0];
    ok("M2 more items than the claimed length", good, &format!(" {long:?}"));
    let far = swap_index([5u32, 0].iter().copied());
    good = far == vec![1, u32::MAX, u32::MAX, u32::MAX, u32::MAX, 0];
    ok("M3 a destination beyond the claimed length grows the result", good, &format!(" {far:?}"));
    let mut buffer = [10u32, 20];
    good = panics("M4", || {
        reorder_index(&mut buffer, &mut [u32::MAX, 0]);
    });
    ok("M4 the marker used as an index panics", good, "");
    good = panics("M5", || {
        reorder_index(&mut [10u32, 20, 30], &mut [0, 0, 1]);
    });
    ok("M5 duplicate destinations panic", good, "");
    good = panics("M6", || {
        reorder_index(&mut [10u32, 20], &mut [0, 5]);
    });
    ok("M6 an index out of range panics", good, "");
    good = panics("M7", || {
        reorder_index(&mut [10u32, 20], &mut [0]);
    });
    ok("M7 lengths that differ panic", good, "");
    // The library keeps working after a caught panic.
    let q = permutation(50, &mut rng);
    let mut buffer: Vec<u32> = (0..50u32).collect();
    reorder_index(&mut buffer, &mut q.clone());
    reorder_index(&mut buffer, &mut swap_index(q.into_iter()));
    ok("M8 the library keeps working after a caught panic", buffer == (0..50u32).collect::<Vec<_>>(), "");

    if FAILED.load(std::sync::atomic::Ordering::SeqCst) {
        std::process::exit(1);
    }
    println!("pass");
}
