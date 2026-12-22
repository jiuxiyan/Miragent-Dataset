# M-043 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `helper` — `fn helper(val: Box<Cell<u8>>, ptr: *const Cell<u8>) -> u8`
  Private top-level function before `main` at the crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `helper(..)` or `.helper(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call the method `.set(..)`.
  - Call `Cell::set(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `set(..)`.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
  - Call the method `.replace(..)`.

You may perform these operations indirectly through `helper`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
