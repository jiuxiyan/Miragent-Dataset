# M-241 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `std::ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
  - Call the method `.write_unaligned(..)`.
  - Call `std::ptr::write_unaligned(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write_unaligned(..)`.
  - Call `ptr::write_unaligned(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write_unaligned(..)`.
  - Call `write_unaligned(..)` or `.write_unaligned(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call the method `.read_unaligned(..)`.
  - Call `std::ptr::read_unaligned(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `read_unaligned(..)`.
  - Call `ptr::read_unaligned(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `read_unaligned(..)`.
  - Call `read_unaligned(..)` or `.read_unaligned(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
