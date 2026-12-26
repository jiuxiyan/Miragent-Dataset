# M-275 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `SendPtr` — `#[derive(Copy, Clone)] struct SendPtr(*mut u8); unsafe impl Send for SendPtr {}`
  Crate root

- `thread_1` — `fn thread_1(p: SendPtr)`
  Crate root

- `thread_2` — `fn thread_2(p: SendPtr)`
  Crate root

- `main` — `fn main()`
  Crate root. The thread body is a closure inside `main`.

## Required operations

The repaired `main` must still perform each core operation below.

- Call `thread_1(..)` or `.thread_1(..)`. Angle-bracket qualification is allowed.
- Call `thread_2(..)` or `.thread_2(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `spawn(..)` or `.spawn(..)`. Angle-bracket qualification is allowed.
  - Call `spawn_scoped(..)` or `.spawn_scoped(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `std::ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Create a shared reference with `&*p` by dereferencing a raw pointer or reference and borrowing the resulting place, as in `let r = &*p;`.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

You may perform these operations indirectly through `thread_1`, `thread_2`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
