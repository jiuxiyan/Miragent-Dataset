# M-202 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `invalid_scalar` — `fn invalid_scalar()`
  Private top-level function at the crate root, called by `main`

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `invalid_scalar(..)` or `.invalid_scalar(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `std::intrinsics::typed_swap_nonoverlapping(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `typed_swap_nonoverlapping(..)`.
  - Call `typed_swap_nonoverlapping(..)` or `.typed_swap_nonoverlapping(..)`. Angle-bracket qualification is allowed.
  - Call `std::ptr::swap_nonoverlapping(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap_nonoverlapping(..)`.
  - Call `ptr::swap_nonoverlapping(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap_nonoverlapping(..)`.
  - Call `swap_nonoverlapping(..)` or `.swap_nonoverlapping(..)`. Angle-bracket qualification is allowed.
  - Call `std::ptr::swap(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap(..)`.
  - Call `ptr::swap(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap(..)`.
  - Call `swap(..)` or `.swap(..)`. Angle-bracket qualification is allowed.
  - Call `std::mem::swap(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap(..)`.
  - Call `mem::swap(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap(..)`.
  - Call `swap_with_slice(..)` or `.swap_with_slice(..)`. Angle-bracket qualification is allowed.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `std::ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
  - Call `write_unaligned(..)` or `.write_unaligned(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `std::intrinsics::typed_swap_nonoverlapping(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `typed_swap_nonoverlapping(..)`.
  - Call `typed_swap_nonoverlapping(..)` or `.typed_swap_nonoverlapping(..)`. Angle-bracket qualification is allowed.
  - Call `std::ptr::swap_nonoverlapping(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap_nonoverlapping(..)`.
  - Call `ptr::swap_nonoverlapping(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap_nonoverlapping(..)`.
  - Call `swap_nonoverlapping(..)` or `.swap_nonoverlapping(..)`. Angle-bracket qualification is allowed.
  - Call `std::ptr::swap(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap(..)`.
  - Call `ptr::swap(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap(..)`.
  - Call `swap(..)` or `.swap(..)`. Angle-bracket qualification is allowed.
  - Call `std::mem::swap(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap(..)`.
  - Call `mem::swap(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `swap(..)`.
  - Call `swap_with_slice(..)` or `.swap_with_slice(..)`. Angle-bracket qualification is allowed.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call `read_unaligned(..)` or `.read_unaligned(..)`. Angle-bracket qualification is allowed.

You may perform these operations indirectly through `invalid_scalar`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
