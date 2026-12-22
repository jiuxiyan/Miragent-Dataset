# M-142 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The program has no other functions, types or impls.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `fdiv_fast(..)` or `.fdiv_fast(..)`. Angle-bracket qualification is allowed.
  - Call `fdiv_algebraic(..)` or `.fdiv_algebraic(..)`. Angle-bracket qualification is allowed.
  - Call `algebraic_div(..)` or `.algebraic_div(..)`. Angle-bracket qualification is allowed.
  - Call `Div::div(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `div(..)`.
  - Use the infix operator `/`. Compound assignment also counts.
  - Call the method `.div(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
