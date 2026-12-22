# M-194 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The SIMD vector type i32x2 is also defined at the crate root, with `#[repr(simd)]` and two `i32` lanes. There are no other functions, methods or impls.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::intrinsics::simd::simd_select(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_select(..)`.
  - Call `core::intrinsics::simd::simd_select(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_select(..)`.
  - Call `std::intrinsics::simd::simd_select_bitmask(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_select_bitmask(..)`.
  - Call `core::intrinsics::simd::simd_select_bitmask(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_select_bitmask(..)`.
  - Call the method `.select(..)`.
  - Call `Mask::select(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `select(..)`.
  - Call `Select::select(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `select(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
