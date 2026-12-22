# M-045 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. Inside `main`, a local `static` X of type `i32` starts at 0. The code casts its address to `*const AtomicI32` and performs one atomic `compare_exchange`.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `AtomicI32::compare_exchange(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `compare_exchange(..)`.
  - Call the method `.compare_exchange(..)`.
  - Call `AtomicI32::compare_exchange_weak(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `compare_exchange_weak(..)`.
  - Call the method `.compare_exchange_weak(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The evaluator calls `main` repeatedly in the same process. The original `static` variables retain their values between calls. The repaired program must remain free of undefined behavior across successive calls.
