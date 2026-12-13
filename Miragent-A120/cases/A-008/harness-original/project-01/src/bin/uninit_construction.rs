//! Safe-only NanoArena usage under the `uninit` feature regime. On compact_arena
//! 0.3.x this reaches `mem::uninitialized()` at construction (Miri UB); on 0.4.0 the
//! feature is a no-op and the backing store is MaybeUninit (sound). All unsafe is hidden
//! inside the `mk_nano_arena!` macro; this crate itself forbids unsafe_code.
#![forbid(unsafe_code)]

use compact_arena::{mk_nano_arena, Idx8};

fn main() {
    mk_nano_arena!(arena);
    let i0: Idx8 = arena.add(10u32);
    let i1: Idx8 = arena.add(20u32);
    let i2: Idx8 = arena.add(30u32);
    assert_eq!(arena[i0], 10u32);
    assert_eq!(arena[i1], 20u32);
    assert_eq!(arena[i2], 30u32);
    arena[i1] = 21u32;
    assert_eq!(arena[i1], 21u32);
    println!(
        "compact_arena uninit-path nano roundtrip ok: {} {} {}",
        arena[i0], arena[i1], arena[i2]
    );
}

