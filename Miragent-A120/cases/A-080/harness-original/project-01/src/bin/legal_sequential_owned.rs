// B248 r33 late-static clean control 1 (byte-identical on both arms): one handle,
// strictly in sequence, single thread. No sharing, so neither bound can matter.

// AUTH-1 unsafe entry (2026-11-23 authorization #1): this crate exposes no safe way
// to install a payload -- `LateStatic::assign` is `pub unsafe fn` on both arms and
// every other entry point panics until a value exists. The `install` helper below
// holds the only unsafe expression in this file: one call to that one function,
// single-threaded, before any thread is spawned. It is the harness entry, not the
// operation under test.

use std::cell::Cell;

use late_static::LateStatic;

fn install(x: &LateStatic<Cell<u32>>, v: Cell<u32>) {
    unsafe { LateStatic::assign(x, v) }
}

fn main() {
    let x: LateStatic<Cell<u32>> = LateStatic::new();
    install(&x, Cell::new(1));
    x.set(x.get() + 1);
    x.set(x.get() + 1);
    println!("seq value={} handles=1 threads=1", x.get());
}
