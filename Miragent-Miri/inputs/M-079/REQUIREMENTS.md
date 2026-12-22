# M-079 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The program also defines `struct EvilSend<T>`(pub T) and `unsafe` impls of Send and Sync. These have no function bodies and only carry raw pointers into threads. They expose no callable interface.

## Required operations

The repaired `main` must still perform each core operation below.

- Call `spawn(..)` or `.spawn(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `join(..)` or `.join(..)`. Angle-bracket qualification is allowed.
  - Call `scope(..)` or `.scope(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call `store(..)` or `.store(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
