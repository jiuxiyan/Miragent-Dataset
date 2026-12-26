# M-296 · Task requirements

Edit only `src/nested/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root

- `Foo` — `struct Foo { field1: u32, field2: Cell<u32> }`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Dereference a pointer or reference with `*p`.
  - Call the method `.as_ref(..)`.
- Perform at least one of the following operations.
  - Call `set(..)` or `.set(..)`. Angle-bracket qualification is allowed.
  - Call `replace(..)` or `.replace(..)`. Angle-bracket qualification is allowed.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
