# M-131 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The program has no other functions, types or impls.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::intrinsics::copy_nonoverlapping(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `copy_nonoverlapping(..)`.
  - Call `std::intrinsics::copy(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `copy(..)`.
  - Call `ptr::copy_nonoverlapping(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `copy_nonoverlapping(..)`.
  - Call `ptr::copy(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `copy(..)`.
  - Call `copy_nonoverlapping(..)` or `.copy_nonoverlapping(..)`. Angle-bracket qualification is allowed.
  - Call `copy(..)` or `.copy(..)`. Angle-bracket qualification is allowed.
  - Call `copy_from(..)` or `.copy_from(..)`. Angle-bracket qualification is allowed.
  - Call `copy_to(..)` or `.copy_to(..)`. Angle-bracket qualification is allowed.
  - Call `copy_from_nonoverlapping(..)` or `.copy_from_nonoverlapping(..)`. Angle-bracket qualification is allowed.
  - Call `copy_to_nonoverlapping(..)` or `.copy_to_nonoverlapping(..)`. Angle-bracket qualification is allowed.
  - Call `copy_from_slice(..)` or `.copy_from_slice(..)`. Angle-bracket qualification is allowed.
  - Call `clone_from_slice(..)` or `.clone_from_slice(..)`. Angle-bracket qualification is allowed.
  - Call `copy_within(..)` or `.copy_within(..)`. Angle-bracket qualification is allowed.
  - Call `clone_from(..)` or `.clone_from(..)`. Angle-bracket qualification is allowed.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call `read_unaligned(..)` or `.read_unaligned(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `std::intrinsics::copy_nonoverlapping(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `copy_nonoverlapping(..)`.
  - Call `std::intrinsics::copy(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `copy(..)`.
  - Call `ptr::copy_nonoverlapping(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `copy_nonoverlapping(..)`.
  - Call `ptr::copy(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `copy(..)`.
  - Call `copy_nonoverlapping(..)` or `.copy_nonoverlapping(..)`. Angle-bracket qualification is allowed.
  - Call `copy(..)` or `.copy(..)`. Angle-bracket qualification is allowed.
  - Call `copy_from(..)` or `.copy_from(..)`. Angle-bracket qualification is allowed.
  - Call `copy_to(..)` or `.copy_to(..)`. Angle-bracket qualification is allowed.
  - Call `copy_from_nonoverlapping(..)` or `.copy_from_nonoverlapping(..)`. Angle-bracket qualification is allowed.
  - Call `copy_to_nonoverlapping(..)` or `.copy_to_nonoverlapping(..)`. Angle-bracket qualification is allowed.
  - Call `copy_from_slice(..)` or `.copy_from_slice(..)`. Angle-bracket qualification is allowed.
  - Call `clone_from_slice(..)` or `.clone_from_slice(..)`. Angle-bracket qualification is allowed.
  - Call `copy_within(..)` or `.copy_within(..)`. Angle-bracket qualification is allowed.
  - Call `clone_from(..)` or `.clone_from(..)`. Angle-bracket qualification is allowed.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `std::ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
  - Call `write_unaligned(..)` or `.write_unaligned(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
