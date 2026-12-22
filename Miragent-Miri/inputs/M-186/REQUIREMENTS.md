# M-186 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. There are no other functions, methods, type definitions or impls. The vector type i32x4 comes from `std::simd`.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::intrinsics::simd::simd_extract(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_extract(..)`.
  - Call `core::intrinsics::simd::simd_extract(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_extract(..)`.
  - Call the method `.extract(..)`.
  - Call `Simd::extract(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `extract(..)`.
  - Call the method `.as_array(..)`.
  - Call `Simd::as_array(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `as_array(..)`.
  - Call the method `.to_array(..)`.
  - Call `Simd::to_array(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `to_array(..)`.
  - Call the method `.as_mut_array(..)`.
  - Call `Simd::as_mut_array(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `as_mut_array(..)`.
  - Call `Index::index(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `index(..)`.
  - Call the method `.index(..)`.
  - Read an element with `v[i]`, as in `let x = v[3];` or `if v[i] == 2`. Subslices such as `v[a..b]`, assignments such as `v[i] = v` and field accesses do not count.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
