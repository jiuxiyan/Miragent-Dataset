// B248 r33 late-static clean control 4 (byte-identical on both arms): the whole value
// is *moved* to a worker. Send comes from the impl that does not change between arms
// (`unsafe impl<T: Send> Send for LateStatic<T>`, src/lib.rs:29 on both), so this is
// legal on both arms and the join orders the accesses. It separates the unchanged
// Send impl from the changed Sync impl.

// AUTH-1 unsafe entry (2026-11-23 authorization #1): this crate exposes no safe way
// to install a payload -- `LateStatic::assign` is `pub unsafe fn` on both arms and
// every other entry point panics until a value exists. The `install` helper below
// holds the only unsafe expression in this file: one call to that one function,
// single-threaded, before any thread is spawned. It is the harness entry, not the
// operation under test.

use std::cell::Cell;
use std::thread;

use late_static::LateStatic;

fn install(x: &LateStatic<Cell<u32>>, v: Cell<u32>) {
    unsafe { LateStatic::assign(x, v) }
}

fn main() {
    let x: LateStatic<Cell<u32>> = LateStatic::new();
    install(&x, Cell::new(3));
    let h = thread::spawn(move || {
        x.set(4);
        x.get()
    });
    let v = h.join().unwrap();
    println!("moved value={} threads=2", v);
}
