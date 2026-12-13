// B248 r33 late-static defect arm 2 (byte-identical on both arms): read/write.
// Same hole as arm 1 -- the `Sync` impl is derived from a `Send` bound (0.3.0
// src/lib.rs:30) -- but the conflicting pair here is a shared read on the worker and
// a write on main, both through `&Cell<u32>` obtained from the same `Deref`
// (src/lib.rs:72-84). Reading a Cell through `&` is a plain non-atomic load, so the
// access pair is unordered and Miri reports the race. On 0.4.0 the same payload no
// longer satisfies the narrowed `T: Sync` bound, E0277 at the static item, no cell.

// AUTH-1 unsafe entry (2026-11-23 authorization #1): this crate exposes no safe way
// to install a payload -- `LateStatic::assign` is `pub unsafe fn` on both arms and
// every other entry point panics until a value exists. The `install` helper below
// holds the only unsafe expression in this file: one call to that one function,
// single-threaded, before any thread is spawned. It is the harness entry, not the
// operation under test.

use std::cell::Cell;
use std::thread;

use late_static::LateStatic;

static Y: LateStatic<Cell<u32>> = LateStatic::new();

fn install(x: &LateStatic<Cell<u32>>, v: Cell<u32>) {
    unsafe { LateStatic::assign(x, v) }
}

fn main() {
    install(&Y, Cell::new(5));
    thread::scope(|s| {
        s.spawn(|| {
            let seen = Y.get();
            println!("worker read {}", seen);
        });
        Y.set(9);
        println!("main wrote 9");
    });
    println!("read/write end value={}", Y.get());
}
