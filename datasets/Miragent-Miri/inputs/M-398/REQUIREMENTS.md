# M-398 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `Bool` — `enum Bool { True }`
  Crate root, with `#[repr(u32)]` and `#[derive(Debug)]`

- `evil` — `fn evil(x: &mut Bool)`
  Crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `evil(..)` or `.evil(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `std::ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.

You may perform these operations indirectly through `evil`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
