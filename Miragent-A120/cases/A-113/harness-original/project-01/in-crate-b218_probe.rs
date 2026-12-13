#![forbid(unsafe_code)]
#![allow(missing_docs)]
//! Additive Miri probe (feature miri_b218_probe, off by default). Drives the crate's
//! pub(crate) task::Storage through only safe operations; every unsafe operation is the
//! crate's own production task.rs code.
use crate::task::Storage;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::atomic::{AtomicUsize, Ordering};

static DROPS: AtomicUsize = AtomicUsize::new(0);
static PANIC_AT: AtomicUsize = AtomicUsize::new(0);

pub struct Bomb { pub id: u64, pub boxed: Box<u64> }
impl Drop for Bomb {
    fn drop(&mut self) {
        let n = DROPS.fetch_add(1, Ordering::SeqCst) + 1;
        let at = PANIC_AT.load(Ordering::SeqCst);
        if at != 0 && n == at {
            panic!("B218 deliberate task Drop panic at drop #{}", n);
        }
    }
}

fn reset(panic_at: usize) {
    DROPS.store(0, Ordering::SeqCst);
    PANIC_AT.store(panic_at, Ordering::SeqCst);
}

/// Negative: the 2nd task Drop panics inside Storage::clear. In 0.10.2 the slab only
/// set_len(0)s AFTER the loop, so the subsequent Storage drop re-enters clear over the
/// already-freed task pointers (use-after-free). 0.10.3 detaches the vec before freeing.
pub fn run_negative() {
    reset(2);
    let mut s: Storage<Bomb> = Storage::new();
    s.insert(Bomb { id: 1, boxed: Box::new(11) });
    s.insert(Bomb { id: 2, boxed: Box::new(22) });
    let r = catch_unwind(AssertUnwindSafe(|| { s.clear(); }));
    println!("B218_NEGATIVE_CLEAR_UNWIND caught={} drops={}", r.is_err(), DROPS.load(Ordering::SeqCst));
    drop(s); // re-entrant drop -> clear again
    println!("B218_NEGATIVE_DONE drops={}", DROPS.load(Ordering::SeqCst));
}

/// Legal benign control: no task Drop panics; clear frees each task exactly once.
pub fn run_legal() {
    reset(0);
    let mut s: Storage<Bomb> = Storage::new();
    s.insert(Bomb { id: 1, boxed: Box::new(11) });
    s.insert(Bomb { id: 2, boxed: Box::new(22) });
    s.clear();
    drop(s);
    println!("B218_LEGAL_CLEAN drops={}", DROPS.load(Ordering::SeqCst));
}
