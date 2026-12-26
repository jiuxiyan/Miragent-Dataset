# M-128 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::intrinsics::assume(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `assume(..)`.
  - Call `core::intrinsics::assume(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `assume(..)`.
  - Call `assume(..)` or `.assume(..)`. Angle-bracket qualification is allowed.
  - Call `std::hint::assert_unchecked(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `assert_unchecked(..)`.
  - Call `assert_unchecked(..)` or `.assert_unchecked(..)`. Angle-bracket qualification is allowed.
  - Call `assert(..)` or `.assert(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
