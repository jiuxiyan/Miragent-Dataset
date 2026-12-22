# M-200 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. There are no functions, methods, impls or type definitions outside `main`.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::intrinsics::simd::simd_masked_store(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_masked_store(..)`.
  - Call `core::intrinsics::simd::simd_masked_store(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_masked_store(..)`.
  - Call `store_select(..)` or `.store_select(..)`. Angle-bracket qualification is allowed.
  - Call `store_select_unchecked(..)` or `.store_select_unchecked(..)`. Angle-bracket qualification is allowed.
  - Call `store_select_ptr(..)` or `.store_select_ptr(..)`. Angle-bracket qualification is allowed.
  - Write by index with `buf[i] = v`. Compound assignments such as `v[i] += 1` also count.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `std::ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
  - Call `write_unaligned(..)` or `.write_unaligned(..)`. Angle-bracket qualification is allowed.
  - Read an element with `buf[i]`, as in `let x = buf[3];` or `if buf[i] == 2`. Subslices such as `buf[a..b]`, assignments such as `buf[i] = v` and field accesses do not count.
  - Call the method `.copy_to_slice(..)`.
  - Call the method `.copy_from_slice(..)`.
  - Call `copy(..)` or `.copy(..)`. Angle-bracket qualification is allowed.
  - Call `std::ptr::copy(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `copy(..)`.
  - Call `ptr::copy(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `copy(..)`.
  - Call `copy_nonoverlapping(..)` or `.copy_nonoverlapping(..)`. Angle-bracket qualification is allowed.
  - Call `std::ptr::copy_nonoverlapping(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `copy_nonoverlapping(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
