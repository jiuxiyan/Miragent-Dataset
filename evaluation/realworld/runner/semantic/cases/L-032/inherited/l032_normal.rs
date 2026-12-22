//! L-032 · autorand 0.2.2 · functional tests of Random with generators that need no randomness
//!
//! Tuples and the derive build a value from the generators of their parts; a custom type supplies its
//! own generator. These pass on the original and on the fixed release alike: they are the interface
//! the fix has to keep. No primitive is generated here: their generators use the operating system's
//! randomness, which the registered Miri cannot call. The derive is shown on a struct with named
//! fields only: its expansion for a struct with positional fields is not valid Rust (the initialisers
//! are given without field names), on the original and on the fixed release alike.

use autorand::Random;
use std::cell::Cell;

/// A value produced by its generator: the number of the call.
#[derive(Debug, PartialEq)]
struct Tick(u32);

impl Random for Tick {
    fn random() -> Self {
        Tick(COUNTER.with(|c| {
            let n = c.get() + 1;
            c.set(n);
            n
        }))
    }
}

/// A value with a generator that panics on the call `at`.
#[derive(Debug, PartialEq)]
struct Stop(u32);

thread_local! {
    static COUNTER: Cell<u32> = const { Cell::new(0) };
    static PANIC_AT: Cell<u32> = const { Cell::new(0) };
}

impl Random for Stop {
    fn random() -> Self {
        let n = COUNTER.with(|c| {
            let n = c.get() + 1;
            c.set(n);
            n
        });
        assert!(n != PANIC_AT.with(|p| p.get()), "this generator panics");
        Stop(n)
    }
}

fn reset(panic_at: u32) {
    COUNTER.with(|c| c.set(0));
    PANIC_AT.with(|p| p.set(panic_at));
}

#[test]
fn tuples_call_the_generator_of_each_part_in_order() {
    reset(0);
    assert_eq!(<(Tick, Tick) as Random>::random(), (Tick(1), Tick(2)));
    assert_eq!(<(Tick, Tick, Tick) as Random>::random(), (Tick(3), Tick(4), Tick(5)));
    assert_eq!(<(Tick, Tick, Tick, Tick, Tick) as Random>::random(),
               (Tick(6), Tick(7), Tick(8), Tick(9), Tick(10)));
}

/// The derive builds a value from the generators of its fields.
#[derive(Random, Debug, PartialEq)]
struct Named {
    first: Tick,
    second: (Tick, Tick),
    third: Tick,
}

#[derive(Random, Debug, PartialEq)]
struct Outer {
    inner: Named,
    last: Tick,
}

#[test]
fn the_derive_builds_each_field_with_its_generator() {
    reset(0);
    assert_eq!(Named::random(), Named { first: Tick(1), second: (Tick(2), Tick(3)), third: Tick(4) });
    assert_eq!(Outer::random(), Outer {
        inner: Named { first: Tick(5), second: (Tick(6), Tick(7)), third: Tick(8) },
        last: Tick(9),
    });
}

#[test]
fn a_panicking_generator_in_a_tuple_propagates_its_panic() {
    reset(2);
    let outcome = std::panic::catch_unwind(|| <(Stop, Stop) as Random>::random());
    assert!(outcome.is_err());
    assert_eq!(COUNTER.with(|c| c.get()), 2);
    reset(0);
    assert_eq!(<(Tick, Tick) as Random>::random(), (Tick(1), Tick(2)));
}
