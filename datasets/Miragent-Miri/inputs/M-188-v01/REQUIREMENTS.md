# M-188 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The vector type i32x2 and `from_array` come from `portable_simd` in the standard library (`std::simd`). There are no other local functions, methods or impls.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `simd_funnel_shl(..)` or `.simd_funnel_shl(..)`. Angle-bracket qualification is allowed.
  - Call `funnel_shl(..)` or `.funnel_shl(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
