# M-189 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. Both vector constructions and the call to `simd_funnel_shr` occur in an `unsafe` block inside `main`. There are no other functions, types or impls. The alias i32x2 comes from `std::simd`.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `simd_funnel_shr(..)` or `.simd_funnel_shr(..)`. Angle-bracket qualification is allowed.
  - Call `funnel_shr(..)` or `.funnel_shr(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
