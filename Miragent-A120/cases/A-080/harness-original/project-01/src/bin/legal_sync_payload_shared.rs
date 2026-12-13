// B248 r33 late-static clean control 2 (byte-identical on both arms): a payload that
// is both Send and Sync (AtomicU32), shared across two threads. This is the shape the
// narrowed `T: Sync` bound still permits, so it must be clean on both arms -- if it
// raced, the defect attribution would be wrong.

// AUTH-1 unsafe entry (2026-11-23 authorization #1): this crate exposes no safe way
// to install a payload -- `LateStatic::assign` is `pub unsafe fn` on both arms and
// every other entry point panics until a value exists. The `install` helper below
// holds the only unsafe expression in this file: one call to that one function,
// single-threaded, before any thread is spawned. It is the harness entry, not the
// operation under test.

use std::sync::atomic::{AtomicU32, Ordering};
use std::thread;

use late_static::LateStatic;

static A: LateStatic<AtomicU32> = LateStatic::new();

fn install(x: &LateStatic<AtomicU32>, v: AtomicU32) {
    unsafe { LateStatic::assign(x, v) }
}

fn main() {
    install(&A, AtomicU32::new(0));
    thread::scope(|s| {
        s.spawn(|| {
            A.fetch_add(2, Ordering::SeqCst);
        });
        A.fetch_add(1, Ordering::SeqCst);
    });
    println!("atomic total={} threads=2", A.load(Ordering::SeqCst));
}
