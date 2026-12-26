# M-065 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call the method `.offset(..)`.
  - Call `offset(..)` or `.offset(..)`. Angle-bracket qualification is allowed.
  - Call the method `.wrapping_offset(..)`.
  - Call `wrapping_offset(..)` or `.wrapping_offset(..)`. Angle-bracket qualification is allowed.
  - Call the method `.add(..)`.
  - Call `add(..)` or `.add(..)`. Angle-bracket qualification is allowed.
  - Call the method `.wrapping_add(..)`.
  - Call `wrapping_add(..)` or `.wrapping_add(..)`. Angle-bracket qualification is allowed.
  - Call the method `.byte_add(..)`.
  - Call `byte_add(..)` or `.byte_add(..)`. Angle-bracket qualification is allowed.
  - Call the method `.wrapping_byte_add(..)`.
  - Call `wrapping_byte_add(..)` or `.wrapping_byte_add(..)`. Angle-bracket qualification is allowed.
  - Call the method `.byte_sub(..)`.
  - Call `byte_sub(..)` or `.byte_sub(..)`. Angle-bracket qualification is allowed.
  - Call the method `.wrapping_byte_sub(..)`.
  - Call `wrapping_byte_sub(..)` or `.wrapping_byte_sub(..)`. Angle-bracket qualification is allowed.
  - Call the method `.sub(..)`.
  - Call `sub(..)` or `.sub(..)`. Angle-bracket qualification is allowed.
  - Call the method `.wrapping_sub(..)`.
  - Call `wrapping_sub(..)` or `.wrapping_sub(..)`. Angle-bracket qualification is allowed.
  - Use the infix operator `+`. Compound assignment also counts.
  - Use the infix operator `-`. Compound assignment also counts.
- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
