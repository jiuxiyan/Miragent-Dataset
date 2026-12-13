// B248 r33 late-static derived control (byte-identical on both arms): the documented
// example from src/lib.rs:1-19, unchanged. The payload here is an ordinary Send +
// Sync struct, so the narrowed bound still accepts it and both arms must print the
// same line.

// AUTH-1 unsafe entry (2026-11-23 authorization #1): this crate exposes no safe way
// to install a payload -- `LateStatic::assign` is `pub unsafe fn` on both arms and
// every other entry point panics until a value exists. The `install` helper below
// holds the only unsafe expression in this file: one call to that one function,
// single-threaded, before any thread is spawned. It is the harness entry, not the
// operation under test.

use late_static::LateStatic;

struct Foo {
    pub value: u32,
}

static FOO: LateStatic<Foo> = LateStatic::new();

fn install(x: &LateStatic<Foo>, v: Foo) {
    unsafe { LateStatic::assign(x, v) }
}

fn main() {
    install(&FOO, Foo { value: 42 });
    println!("documented example value={}", FOO.value);
}
