# M-111 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `myfun` — `fn myfun(ptr: *mut i32) -> i32`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `myfun(..)` or `.myfun(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.

You may perform these operations indirectly through `myfun`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
