# M-211 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The right shift occurs in an `unsafe` block inside `main`. The program has no other functions, types or impls.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `unchecked_shr(..)` or `.unchecked_shr(..)`. Angle-bracket qualification is allowed.
  - Use the infix operator `>>`. Compound assignment also counts.
  - Call `Shr::shr(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `shr(..)`.
  - Call the method `.shr(..)`.
  - Call `checked_shr(..)` or `.checked_shr(..)`. Angle-bracket qualification is allowed.
  - Call `wrapping_shr(..)` or `.wrapping_shr(..)`. Angle-bracket qualification is allowed.
  - Call `overflowing_shr(..)` or `.overflowing_shr(..)`. Angle-bracket qualification is allowed.
  - Call `i64::shr(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `shr(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
