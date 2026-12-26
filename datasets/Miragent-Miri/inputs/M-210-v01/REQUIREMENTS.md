# M-210 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The core operation is a single call in an `unsafe` block inside `main`. There are no other functions, methods or types.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `unchecked_shl(..)` or `.unchecked_shl(..)`. Angle-bracket qualification is allowed.
  - Use the infix operator `<<`. Compound assignment also counts.
  - Call `Shl::shl(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `shl(..)`.
  - Call `i8::shl(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `shl(..)`.
  - Call the method `.shl(..)`.
  - Call `checked_shl(..)` or `.checked_shl(..)`. Angle-bracket qualification is allowed.
  - Call `wrapping_shl(..)` or `.wrapping_shl(..)`. Angle-bracket qualification is allowed.
  - Call `overflowing_shl(..)` or `.overflowing_shl(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
