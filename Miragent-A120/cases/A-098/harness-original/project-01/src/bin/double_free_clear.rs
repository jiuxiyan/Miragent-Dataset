//! RUSTSEC-2026-0292 reproduction harness (safe code only).
//!
//! `Chunk::clear` in imbl-sized-chunks 0.1.3 drops elements before committing
//! the left/right metadata. A panicking element Drop aborts that metadata
//! update, so when the Chunk itself is later dropped its destructor walks the
//! stale range and drops already-freed elements again -> double free
//! (CWE-415) / use-after-free (CWE-416), reachable from safe Rust.
//!
//! 0.2.0 commits the metadata first through a DropGuard, so the Chunk drop
//! after unwinding walks an empty range: no second drop and no UB.
#![forbid(unsafe_code)]

use imbl_sized_chunks::Chunk;
use std::panic::{catch_unwind, AssertUnwindSafe};

#[allow(dead_code)]
enum Elem {
    /// Dropped normally: the inner Vec is freed by ordinary drop glue.
    Normal(Vec<u8>),
    /// Its Drop impl always panics, aborting the slice drop_in_place midway.
    Panic,
}

impl Drop for Elem {
    fn drop(&mut self) {
        if let Elem::Panic = self {
            panic!("intentional panic from Elem::Panic drop");
        }
    }
}

fn main() {
    let mut chunk: Chunk<Elem, 8> = Chunk::new();
    chunk.push_back(Elem::Normal(vec![1u8, 2, 3, 4]));
    chunk.push_back(Elem::Panic);

    // clear() drops slot 0 (its Vec is freed), then panics on slot 1.
    let caught = catch_unwind(AssertUnwindSafe(|| chunk.clear()));
    assert!(caught.is_err(), "element Drop must panic inside clear()");

    // `chunk` leaves scope here.
    // 0.1.3: stale left/right -> slot 0 dropped again -> Miri double-free UB.
    // 0.2.0: metadata already committed to empty -> nothing re-dropped -> clean.
}
