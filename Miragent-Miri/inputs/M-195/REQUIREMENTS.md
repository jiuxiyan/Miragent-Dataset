# M-195 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The original also defines the SIMD vector type i32x2 at the crate root, with `#[repr(simd)]` and two `i32` lanes. There are no other functions, methods or impls.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::intrinsics::simd::simd_shl(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_shl(..)`.
  - Call `core::intrinsics::simd::simd_shl(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `simd_shl(..)`.
  - Use the infix operator `<<`. Compound assignment also counts.
  - Call `Shl::shl(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `shl(..)`.
  - Call the method `.shl(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
