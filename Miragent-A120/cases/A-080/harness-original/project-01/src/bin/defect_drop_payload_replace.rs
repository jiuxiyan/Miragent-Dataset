// B248 r33 late-static defect arm 3 (byte-identical on both arms): payload with Drop.
// The payload is `Cell<Vec<u32>>`: still Send, still not Sync, so 0.3.0 again accepts
// it as a `static` payload. Both threads now *replace* the value, so each thread both
// writes the cell slot and drops the previous heap buffer. The slot write is
// non-atomic and the two replacements are unordered, so Miri reports the race; the
// consequence is richer than arm 1/2 because ownership of the heap payload and of its
// destructor is now split across threads. On 0.4.0 `Cell<Vec<u32>>` is not Sync,
// E0277 at the static item, no cell runs.

// AUTH-1 unsafe entry (2026-11-23 authorization #1): this crate exposes no safe way
// to install a payload -- `LateStatic::assign` is `pub unsafe fn` on both arms and
// every other entry point panics until a value exists. The `install` helper below
// holds the only unsafe expression in this file: one call to that one function,
// single-threaded, before any thread is spawned. It is the harness entry, not the
// operation under test.

use std::cell::Cell;
use std::thread;

use late_static::LateStatic;

static V: LateStatic<Cell<Vec<u32>>> = LateStatic::new();

fn install(x: &LateStatic<Cell<Vec<u32>>>, v: Cell<Vec<u32>>) {
    unsafe { LateStatic::assign(x, v) }
}

fn main() {
    install(&V, Cell::new(vec![0u32; 7]));
    thread::scope(|s| {
        s.spawn(|| {
            V.set(vec![1u32; 7]);
            println!("worker replaced with 1s");
        });
        V.set(vec![2u32; 7]);
        println!("main replaced with 2s");
    });
    println!("drop payload end len={}", V.take().len());
}
