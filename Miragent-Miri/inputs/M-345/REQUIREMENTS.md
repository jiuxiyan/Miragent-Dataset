# M-345 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `foo` — `unsafe fn foo(x: *const S) -> u8`
  Private function at the crate root

- `S` — `#[repr(C)] pub struct S { x: u8, y: u32 }`
  Crate root, with private fields x and y

## Required operations

The repaired `main` must still perform each core operation below.

- Call `foo(..)` or `.foo(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
