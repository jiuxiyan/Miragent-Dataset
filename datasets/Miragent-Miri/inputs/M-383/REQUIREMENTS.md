# M-383 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `E` — `enum E { A, B, C }`
  Top-level enum before cast at the crate root, with `#[derive(Copy, Clone)]` and `#[allow(unused)]`. Its three fieldless variants have discriminants 0, 1 and 2, in that order.

- `cast` — `fn cast(ptr: *const E)`
  Top-level function before `main` at the crate root

- `main` — `fn main()`
  Top-level function at the crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `cast(..)` or `.cast(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

You may perform these operations indirectly through `cast`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
