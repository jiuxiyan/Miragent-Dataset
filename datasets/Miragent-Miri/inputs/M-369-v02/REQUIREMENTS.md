# M-369 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `f` — `fn f() -> NonZero<u32>`
  Crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `f(..)` or `.f(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `std::mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `core::mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `transmute(..)` or `.transmute(..)`. Angle-bracket qualification is allowed.
  - Write the function pointer type `fn(..)` explicitly in `main`, as in `let f: fn() = ..` or `x as fn()`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
