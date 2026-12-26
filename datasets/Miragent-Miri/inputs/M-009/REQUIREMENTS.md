# M-009 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The async block and the closure passed to `core::future::poll_fn` are expressions inside `main`, with no top-level functions of their own.

## Required operations

The repaired `main` must still perform each core operation below.

- Call `poll(..)` or `.poll(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `as_ref(..)` or `.as_ref(..)`. Angle-bracket qualification is allowed.
  - Call `into_ref(..)` or `.into_ref(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call `set(..)` or `.set(..)`. Angle-bracket qualification is allowed.
  - Call `store(..)` or `.store(..)`. Angle-bracket qualification is allowed.
  - Call `replace(..)` or `.replace(..)`. Angle-bracket qualification is allowed.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
