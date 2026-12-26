# M-037 · Task requirements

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

- Call `spawn(..)` or `.spawn(..)`. Angle-bracket qualification is allowed.
- Call `thread_1(..)` or `.thread_1(..)`. Angle-bracket qualification is allowed.
- Call `thread_2(..)` or `.thread_2(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Dereference a pointer or reference with `*p`.
  - Call the method `.as_mut(..)`.

You may perform these operations indirectly through `thread_1`, `thread_2`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
