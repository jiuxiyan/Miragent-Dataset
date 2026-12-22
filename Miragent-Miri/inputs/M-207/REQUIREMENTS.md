# M-207 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `unchecked_mul(..)` or `.unchecked_mul(..)`. Angle-bracket qualification is allowed.
  - Use the infix operator `*`. Compound assignment also counts.
  - Call `Mul::mul(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `mul(..)`.
  - Call `u16::mul(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `mul(..)`.
  - Call the method `.mul(..)`.
  - Call `checked_mul(..)` or `.checked_mul(..)`. Angle-bracket qualification is allowed.
  - Call `wrapping_mul(..)` or `.wrapping_mul(..)`. Angle-bracket qualification is allowed.
  - Call `saturating_mul(..)` or `.saturating_mul(..)`. Angle-bracket qualification is allowed.
  - Call `overflowing_mul(..)` or `.overflowing_mul(..)`. Angle-bracket qualification is allowed.
  - Call `widening_mul(..)` or `.widening_mul(..)`. Angle-bracket qualification is allowed.
  - Call `carrying_mul(..)` or `.carrying_mul(..)`. Angle-bracket qualification is allowed.
  - Call `strict_mul(..)` or `.strict_mul(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
