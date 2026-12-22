# M-044 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `TwoPtrs` — `type TwoPtrs = i128 (target_pointer_width = "64")/ type TwoPtrs = i64 (target_pointer_width = "32") as a two-word integer alias, size_of::<TwoPtrs>() == 2 * size_of::<usize>()`
  Crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Use the infix operator `&`. Compound assignment also counts.
  - Call `BitAnd::bitand(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `bitand(..)`.
  - Call the method `.bitand(..)`.
  - Use the infix operator `|`. Compound assignment also counts.
  - Call `BitOr::bitor(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `bitor(..)`.
  - Call the method `.bitor(..)`.
  - Use the infix operator `^`. Compound assignment also counts.
  - Call `BitXor::bitxor(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `bitxor(..)`.
  - Call the method `.bitxor(..)`.
  - Call `Not::not(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `not(..)`.
  - Call the method `.not(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
