# M-342 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The atomic read occurs directly inside `main`. There are no other top-level items.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call `read_unaligned(..)` or `.read_unaligned(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.
  - Call `std::intrinsics::atomic_load(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `atomic_load(..)`.
  - Call `core::intrinsics::atomic_load(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `atomic_load(..)`.
  - Call `atomic_load(..)` or `.atomic_load(..)`. Angle-bracket qualification is allowed.
  - Call `AtomicU64::load(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `load(..)`.
  - Call the method `.load(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
