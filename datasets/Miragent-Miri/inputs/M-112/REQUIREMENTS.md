# M-112 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Entry function at the crate root

- `myfun` — `fn myfun(ptr: *mut i32) -> i32`
  Top-level function at the crate root

- `myfun2` — `fn myfun2(ptr: *mut i32) -> i32`
  Top-level function at the crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `myfun(..)` or `.myfun(..)`. Angle-bracket qualification is allowed.
- Use the tail call `become myfun2(..)`. An ordinary call does not count.

You may perform these operations indirectly through `myfun`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
