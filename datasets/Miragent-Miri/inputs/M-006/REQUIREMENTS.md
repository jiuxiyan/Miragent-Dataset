# M-006 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `alloc(..)` or `.alloc(..)`. Angle-bracket qualification is allowed.
  - Call `allocate(..)` or `.allocate(..)`. Angle-bracket qualification is allowed.
  - Call `GlobalAlloc::alloc(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `alloc(..)`.
  - Call `into_raw(..)` or `.into_raw(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `realloc(..)` or `.realloc(..)`. Angle-bracket qualification is allowed.
  - Call the method `.grow(..)`.
  - Call `Allocator::grow(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `grow(..)`.
  - Call `GlobalAlloc::realloc(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `realloc(..)`.
- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
