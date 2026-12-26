# M-250 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `HasDrop` — `#[repr(transparent)] struct HasDrop;`
  Crate root

- `drop` — `fn drop(&mut self)`
  Crate root, inside impl Drop for HasDrop

- `P` — `static mut P: *mut u8`
  Crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.
- Perform at least one of the following operations.
  - Call `core::ptr::drop_in_place(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `drop_in_place(..)`.
  - Call `std::ptr::drop_in_place(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `drop_in_place(..)`.
  - Call `ptr::drop_in_place(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `drop_in_place(..)`.
  - Call `drop_in_place(..)` or `.drop_in_place(..)`. Angle-bracket qualification is allowed.
  - Call `drop(..)` or `.drop(..)`. Angle-bracket qualification is allowed.

You may perform these operations indirectly through `drop`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The evaluator calls `main` repeatedly in the same process. The original `static` variables retain their values between calls. The repaired program must remain free of undefined behavior across successive calls.
