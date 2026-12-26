# M-218 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root

- `lol` — `fn lol()`
  Crate root

- `wut` — `fn wut()`
  Crate root

- `Never` — `enum Never {}`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `lol(..)` or `.lol(..)`. Angle-bracket qualification is allowed.
- Call `wut(..)` or `.wut(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Dereference a pointer or reference with `*p`.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
