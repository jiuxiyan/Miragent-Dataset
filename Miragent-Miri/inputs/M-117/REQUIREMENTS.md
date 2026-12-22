# M-117 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `S1` — `#[repr(C)] struct S1(NonZero<i32>);`
  Crate root, before `main`. The private field is at position 0.

- `S2` — `#[repr(C)] struct S2(i32);`
  Crate root, immediately after struct S1. The private field is at position 0.

- `callee` — `fn callee(_s: S2)`
  Crate root, before `main`, with an empty body

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `fnptr(..)` or `.fnptr(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
