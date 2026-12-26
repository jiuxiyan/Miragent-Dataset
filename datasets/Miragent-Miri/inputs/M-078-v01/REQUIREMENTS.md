# M-078 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. Both writer threads use closures inside `main`, with no top-level functions of their own.

## Required operations

The repaired `main` must still perform each core operation below.

- Call `spawn(..)` or `.spawn(..)`. Angle-bracket qualification is allowed.
- Call `join(..)` or `.join(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
