# M-294 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `f` — `fn f(x: u32)`
  Top-level function at the crate root

- `g` — `fn g(_: i32)`
  Top-level function at the crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `f(..)` or `.f(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Use the tail call `become g(..)`. An ordinary call does not count.

You may perform these operations indirectly through `f`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
