# M-136 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The program has no other functions, types or impls.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `exact_div(..)` or `.exact_div(..)`. Angle-bracket qualification is allowed.
  - Use the infix operator `/`. Compound assignment also counts.
  - Call `Div::div(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `div(..)`.
  - Call the method `.div(..)`.
  - Call `checked_div(..)` or `.checked_div(..)`. Angle-bracket qualification is allowed.
  - Call `wrapping_div(..)` or `.wrapping_div(..)`. Angle-bracket qualification is allowed.
  - Call `checked_div_exact(..)` or `.checked_div_exact(..)`. Angle-bracket qualification is allowed.
  - Call `div_exact(..)` or `.div_exact(..)`. Angle-bracket qualification is allowed.
  - Call `unchecked_div_exact(..)` or `.unchecked_div_exact(..)`. Angle-bracket qualification is allowed.
  - Call `saturating_div(..)` or `.saturating_div(..)`. Angle-bracket qualification is allowed.
  - Call `overflowing_div(..)` or `.overflowing_div(..)`. Angle-bracket qualification is allowed.
  - Call `i32::div(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `div(..)`.
  - Call `strict_div(..)` or `.strict_div(..)`. Angle-bracket qualification is allowed.
  - Call `unchecked_div(..)` or `.unchecked_div(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
