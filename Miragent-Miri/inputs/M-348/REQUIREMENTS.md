# M-348 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `raw_to_ref` — `unsafe fn raw_to_ref<'a, T>(x: *const T) -> &'a T`
  Top-level `unsafe` `fn` at the crate root, line 14 of the original after comment removal

- `Foo` — `#[repr(packed)] struct Foo { x: i32, y: i32 }`
  Private struct at the crate root, lines 8–12 of the original after comment removal

## Required operations

The repaired `main` must still perform each core operation below.

- Call `raw_to_ref(..)` or `.raw_to_ref(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
