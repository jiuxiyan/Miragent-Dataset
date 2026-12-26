# M-190 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The original also imports use `std::simd`::* at the crate root. There are no other functions, methods, impls or type definitions.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `Simd::gather_select_unchecked(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `gather_select_unchecked(..)`.
  - Call `gather_select_unchecked(..)` or `.gather_select_unchecked(..)`. Angle-bracket qualification is allowed.
  - Call `Simd::gather_select(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `gather_select(..)`.
  - Call `gather_select(..)` or `.gather_select(..)`. Angle-bracket qualification is allowed.
  - Call `Simd::gather_or(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `gather_or(..)`.
  - Call `gather_or(..)` or `.gather_or(..)`. Angle-bracket qualification is allowed.
  - Call `Simd::gather_or_default(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `gather_or_default(..)`.
  - Call `gather_or_default(..)` or `.gather_or_default(..)`. Angle-bracket qualification is allowed.
  - Call `Simd::gather_select_ptr(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `gather_select_ptr(..)`.
  - Call `gather_select_ptr(..)` or `.gather_select_ptr(..)`. Angle-bracket qualification is allowed.
  - Call `Simd::gather_ptr(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `gather_ptr(..)`.
  - Call `gather_ptr(..)` or `.gather_ptr(..)`. Angle-bracket qualification is allowed.
  - Read an element with `vec[i]`, as in `let x = vec[3];` or `if vec[i] == 2`. Subslices such as `vec[a..b]`, assignments such as `vec[i] = v` and field accesses do not count.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
