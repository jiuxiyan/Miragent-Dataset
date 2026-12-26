# M-193 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. Both Simd vectors, the mask and the `unsafe` block are defined and used inside `main`. There are no other top-level items.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `scatter_select_unchecked(..)` or `.scatter_select_unchecked(..)`. Angle-bracket qualification is allowed.
  - Call `scatter_select(..)` or `.scatter_select(..)`. Angle-bracket qualification is allowed.
  - Call `scatter(..)` or `.scatter(..)`. Angle-bracket qualification is allowed.
  - Call `scatter_select_ptr(..)` or `.scatter_select_ptr(..)`. Angle-bracket qualification is allowed.
  - Call `scatter_ptr(..)` or `.scatter_ptr(..)`. Angle-bracket qualification is allowed.
  - Call `core::intrinsics::simd::simd_scatter(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_scatter(..)`.
  - Call `std::intrinsics::simd::simd_scatter(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_scatter(..)`.
  - Write by index with `buf[i] = v`. Compound assignments such as `v[i] += 1` also count.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
  - Read an element with `vec[i]`, as in `let x = vec[3];` or `if vec[i] == 2`. Subslices such as `vec[a..b]`, assignments such as `vec[i] = v` and field accesses do not count.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
