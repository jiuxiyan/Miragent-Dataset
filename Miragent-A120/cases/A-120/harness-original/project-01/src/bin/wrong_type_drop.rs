//! RUSTSEC-2024-0021 reproduction harness (safe code only).
//!
//! `WrapErr::wrap_err` on a `Result<_, E: std::error::Error>` builds a
//! `ContextError<D, E>` via `Report::from_msg`. After `downcast::<E>()` reads
//! the E value out, eyre 0.6.11 `context_drop_rest` reinterprets the
//! remaining D slot as E and runs E's drop glue on it. With D = &'static str
//! (16-byte fat pointer) and E = Bomb (heap String + u64), the String drop
//! reads bogus pointers from the &str bytes -> Miri UB.
//!
//! 0.6.12 casts the slot to its real type D, whose drop is trivial -> clean.
#![forbid(unsafe_code)]

use eyre::{Report, WrapErr};

#[derive(Debug)]
struct Bomb {
    // Heap allocation gives Miri a tracked allocation to flag on the bad drop;
    // the extra u64 makes Bomb's layout clearly differ from &'static str.
    payload: String,
    id: u64,
}

impl std::fmt::Display for Bomb {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "bomb #{}", self.id)
    }
}

impl std::error::Error for Bomb {}

fn main() {
    let result: Result<(), Bomb> = Err(Bomb {
        payload: String::from("heap-allocated payload"),
        id: 42,
    });
    let report: Report = result
        .wrap_err("context attached by wrap_err")
        .unwrap_err();
    // The UB (0.6.11) fires inside downcast while dropping the residual slot.
    let bomb = report.downcast::<Bomb>().expect("Bomb downcast should succeed");
    assert_eq!(bomb.id, 42);
}
