# M-183 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `unchecked_rem(..)` or `.unchecked_rem(..)`. Angle-bracket qualification is allowed.
  - Use the infix operator `%`. Compound assignment also counts.
  - Call `Rem::rem(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `rem(..)`.
  - Call `u32::rem(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `rem(..)`.
  - Call the method `.rem(..)`.
  - Call `checked_rem(..)` or `.checked_rem(..)`. Angle-bracket qualification is allowed.
  - Call `wrapping_rem(..)` or `.wrapping_rem(..)`. Angle-bracket qualification is allowed.
  - Call `overflowing_rem(..)` or `.overflowing_rem(..)`. Angle-bracket qualification is allowed.
  - Call `strict_rem(..)` or `.strict_rem(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
