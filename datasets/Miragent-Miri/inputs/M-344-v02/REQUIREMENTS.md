# M-344 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `MuchAlign` — `#[repr(align(256))] #[derive(Debug)] struct MuchAlign;`
  Private unit struct at the crate root, lines 5–7 of the original after comment removal

- `main` — `fn main()`
  Crate root. This is the only top-level function.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `std::ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
  - Call `write_unaligned(..)` or `.write_unaligned(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Create a shared reference with `&*p` by dereferencing a raw pointer or reference and borrowing the resulting place, as in `let r = &*p;`.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call `read_unaligned(..)` or `.read_unaligned(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
