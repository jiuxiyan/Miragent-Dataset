# M-185 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. Both vectors and the call to `simd_div` are in an `unsafe` block inside `main`.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::intrinsics::simd::simd_div(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_div(..)`.
  - Call `core::intrinsics::simd::simd_div(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_div(..)`.
  - Use the infix operator `/`. Compound assignment also counts.
  - Call `Div::div(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `div(..)`.
  - Call the method `.div(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
