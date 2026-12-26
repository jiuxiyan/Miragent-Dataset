# M-212 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The program has no other functions, types or impls.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `unchecked_sub(..)` or `.unchecked_sub(..)`. Angle-bracket qualification is allowed.
  - Use the infix operator `-`. Compound assignment also counts.
  - Call `Sub::sub(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `sub(..)`.
  - Call `u32::sub(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `sub(..)`.
  - Call the method `.sub(..)`.
  - Call `checked_sub(..)` or `.checked_sub(..)`. Angle-bracket qualification is allowed.
  - Call `wrapping_sub(..)` or `.wrapping_sub(..)`. Angle-bracket qualification is allowed.
  - Call `saturating_sub(..)` or `.saturating_sub(..)`. Angle-bracket qualification is allowed.
  - Call `overflowing_sub(..)` or `.overflowing_sub(..)`. Angle-bracket qualification is allowed.
  - Call `strict_sub(..)` or `.strict_sub(..)`. Angle-bracket qualification is allowed.
  - Call `borrowing_sub(..)` or `.borrowing_sub(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
