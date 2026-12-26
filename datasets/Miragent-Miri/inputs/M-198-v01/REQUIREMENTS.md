# M-198 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The construction of buf and the masked read of four lanes occur in an `unsafe` block inside `main`.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::intrinsics::simd::simd_masked_load(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_masked_load(..)`.
  - Call `core::intrinsics::simd::simd_masked_load(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_masked_load(..)`.
  - Call `load_select(..)` or `.load_select(..)`. Angle-bracket qualification is allowed.
  - Call `load_select_unchecked(..)` or `.load_select_unchecked(..)`. Angle-bracket qualification is allowed.
  - Call `load_select_ptr(..)` or `.load_select_ptr(..)`. Angle-bracket qualification is allowed.
  - Call `gather_select(..)` or `.gather_select(..)`. Angle-bracket qualification is allowed.
  - Call `gather_select_unchecked(..)` or `.gather_select_unchecked(..)`. Angle-bracket qualification is allowed.
  - Call `gather_select_ptr(..)` or `.gather_select_ptr(..)`. Angle-bracket qualification is allowed.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call `read_unaligned(..)` or `.read_unaligned(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.
  - Read an element with `buf[i]`, as in `let x = buf[3];` or `if buf[i] == 2`. Subslices such as `buf[a..b]`, assignments such as `buf[i] = v` and field accesses do not count.
  - Call `Simd::from_array(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `from_array(..)`.
  - Call `from_slice(..)` or `.from_slice(..)`. Angle-bracket qualification is allowed.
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
