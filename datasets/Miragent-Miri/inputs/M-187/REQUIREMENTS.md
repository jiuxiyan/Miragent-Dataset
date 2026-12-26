# M-187 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. Vector construction and the call to `to_int_unchecked` occur in an `unsafe` block inside `main`.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call the method `.to_int_unchecked(..)`.
  - Call `SimdFloat::to_int_unchecked(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `to_int_unchecked(..)`.
  - Call the method `.cast(..)`.
  - Call `SimdFloat::cast(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `cast(..)`.
  - Call `core::intrinsics::simd::simd_cast(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_cast(..)`.
  - Call `std::intrinsics::simd::simd_cast(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_cast(..)`.
  - Call `core::intrinsics::simd::simd_as(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_as(..)`.
  - Call `std::intrinsics::simd::simd_as(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_as(..)`.
  - Use a cast `x as T` where the type starts with `i32`, as in `f as i32`. An alias such as `use a::b as c` does not count.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
