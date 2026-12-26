# M-082 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. All six thread bodies (four setup threads and two writers) are closures inside `main`, with no top-level functions of their own.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `spawn(..)` or `.spawn(..)`. Angle-bracket qualification is allowed.
  - Call `spawn_scoped(..)` or `.spawn_scoped(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
  - Call `store(..)` or `.store(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `join(..)` or `.join(..)`. Angle-bracket qualification is allowed.
  - Call `scope(..)` or `.scope(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
