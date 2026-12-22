# M-205 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The program has no other functions, types or impls.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `unchecked_add(..)` or `.unchecked_add(..)`. Angle-bracket qualification is allowed.
  - Use the infix operator `+`. Compound assignment also counts.
  - Call `Add::add(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `add(..)`.
  - Call the method `.add(..)`.
  - Call `checked_add(..)` or `.checked_add(..)`. Angle-bracket qualification is allowed.
  - Call `wrapping_add(..)` or `.wrapping_add(..)`. Angle-bracket qualification is allowed.
  - Call `saturating_add(..)` or `.saturating_add(..)`. Angle-bracket qualification is allowed.
  - Call `overflowing_add(..)` or `.overflowing_add(..)`. Angle-bracket qualification is allowed.
  - Call `i16::add(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `add(..)`.
  - Call `strict_add(..)` or `.strict_add(..)`. Angle-bracket qualification is allowed.
  - Call `carrying_add(..)` or `.carrying_add(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
