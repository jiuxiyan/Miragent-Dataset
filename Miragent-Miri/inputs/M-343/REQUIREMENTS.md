# M-343 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. This is the only top-level function.

- `HasDrop` — `#[repr(transparent)] struct HasDrop(u8), also implementing Drop (drop(&mut self) has an empty body)`
  Private type at the crate root

- `PartialDrop` — `#[repr(C, align(2))] struct PartialDrop { a: HasDrop, b: u8 }`
  Private type at the crate root, with private fields a and b

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `core::ptr::drop_in_place(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `drop_in_place(..)`.
  - Call `std::ptr::drop_in_place(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `drop_in_place(..)`.
  - Call `ptr::drop_in_place(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `drop_in_place(..)`.
  - Call `drop_in_place(..)` or `.drop_in_place(..)`. Angle-bracket qualification is allowed.
  - Call `drop(..)` or `.drop(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
