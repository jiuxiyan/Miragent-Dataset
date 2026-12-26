# M-014 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `safe` — `fn safe(x: &i32, y: &mut Cell<i32>)`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `safe(..)` or `.safe(..)`. Angle-bracket qualification is allowed.
  - Call `safe_raw(..)` or `.safe_raw(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
