# M-384 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `Foo` — `pub enum Foo { A, B, C, D }`
  Top-level enum before `main` at the crate root, with `#[repr(C)]`. Its four fieldless variants have implicit discriminants 0, 1, 2 and 3, in that order.

- `main` — `fn main()`
  Top-level function at the crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `core::mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `transmute(..)` or `.transmute(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `std::mem::discriminant(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `discriminant(..)`.
  - Call `core::mem::discriminant(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `discriminant(..)`.
  - Call `mem::discriminant(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `discriminant(..)`.
  - Call `discriminant(..)` or `.discriminant(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
