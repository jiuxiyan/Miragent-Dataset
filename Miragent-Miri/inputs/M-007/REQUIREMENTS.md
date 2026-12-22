# M-007 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The program has no other functions, types or impls.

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
  - Call `deallocate(..)` or `.deallocate(..)`. Angle-bracket qualification is allowed.
  - Call `dealloc(..)` or `.dealloc(..)`. Angle-bracket qualification is allowed.
  - Call `GlobalAlloc::dealloc(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `dealloc(..)`.
  - Call `from_raw(..)` or `.from_raw(..)`. Angle-bracket qualification is allowed.
  - Call `from_raw_parts(..)` or `.from_raw_parts(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
