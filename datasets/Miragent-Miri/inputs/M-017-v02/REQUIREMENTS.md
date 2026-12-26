# M-017 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `safe::split_at_mut` — `pub fn split_at_mut<T>(self_: &mut [T], mid: usize) -> (&mut [T], &mut [T])`
  Module safe at the crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `safe::split_at_mut(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `split_at_mut(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
