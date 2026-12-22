# M-107 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `S` — `pub struct S(i32);`
  Top-level item before `main` at the crate root

- `callee` — `fn callee(x: S, ptr: *mut S)`
  Private top-level function after `main` at the crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `callee(..)` or `.callee(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.

You may perform these operations indirectly through `callee`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
