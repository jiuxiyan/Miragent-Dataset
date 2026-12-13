// B248 r33 late-static RUSTSEC-2020-0102 defect arm 1 (byte-identical on both arms).
// 0.3.0 declares `unsafe impl<T: Send> Sync for LateStatic<T>` (src/lib.rs:30), so a
// LateStatic<Cell<u32>> -- a payload that is Send but not Sync -- is a legal `static`,
// and a shared `&` to it is Send. Both threads then reach the payload through
// `impl Deref for LateStatic<T>` (src/lib.rs:72-84), which hands out `&Cell<u32>`, and
// `Cell::set` writes it without atomics. Under the pinned Miri with default Stacked
// Borrows this is a data race between two non-atomic writes on two threads.
// 0.4.0 narrows the bound to `T: Sync` (src/lib.rs:30), so the very same program now
// fails to compile at the static item itself -- E0277, `Cell<u32>` cannot be shared
// between threads safely -- and no cell runs.

// AUTH-1 unsafe entry (2026-11-23 authorization #1): this crate exposes no safe way
// to install a payload -- `LateStatic::assign` is `pub unsafe fn` on both arms and
// every other entry point panics until a value exists. The `install` helper below
// holds the only unsafe expression in this file: one call to that one function,
// single-threaded, before any thread is spawned. It is the harness entry, not the
// operation under test.

use std::cell::Cell;
use std::thread;

use late_static::LateStatic;

static X: LateStatic<Cell<u32>> = LateStatic::new();

fn install(x: &LateStatic<Cell<u32>>, v: Cell<u32>) {
    unsafe { LateStatic::assign(x, v) }
}

fn main() {
    install(&X, Cell::new(0));
    thread::scope(|s| {
        s.spawn(|| {
            X.set(2);
            println!("worker wrote 2");
        });
        X.set(1);
        println!("main wrote 1");
    });
    println!("shared cell end value={}", X.get());
}
