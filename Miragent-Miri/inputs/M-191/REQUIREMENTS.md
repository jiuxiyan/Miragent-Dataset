# M-191 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. Mask vector construction and the any reduction occur in an `unsafe` block inside `main`.

- `i32x2` — `struct i32x2([i32; 2])`
  Crate root. A `#[repr(simd)]` struct with two `i32` lanes and no methods or impls.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::intrinsics::simd::simd_reduce_any(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_reduce_any(..)`.
  - Call `core::intrinsics::simd::simd_reduce_any(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_reduce_any(..)`.
  - Call `Mask::any(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `any(..)`.
  - Call the method `.any(..)`.
  - Call `Iterator::any(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `any(..)`.
  - Call `SimdInt::reduce_or(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `reduce_or(..)`.
  - Call the method `.reduce_or(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
