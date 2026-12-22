# M-096 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. All three thread bodies are closures inside `main`, with no top-level functions of their own.

## Required operations

The repaired `main` must still perform each core operation below.

- Call `spawn(..)` or `.spawn(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.
- Perform at least one of the following operations.
  - Call `store(..)` or `.store(..)`. Angle-bracket qualification is allowed.
  - Call `swap(..)` or `.swap(..)`. Angle-bracket qualification is allowed.
  - Call `compare_exchange(..)` or `.compare_exchange(..)`. Angle-bracket qualification is allowed.
  - Call `compare_exchange_weak(..)` or `.compare_exchange_weak(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `swap(..)` or `.swap(..)`. Angle-bracket qualification is allowed.
  - Call `compare_exchange(..)` or `.compare_exchange(..)`. Angle-bracket qualification is allowed.
  - Call `compare_exchange_weak(..)` or `.compare_exchange_weak(..)`. Angle-bracket qualification is allowed.
  - Call `fetch_add(..)` or `.fetch_add(..)`. Angle-bracket qualification is allowed.
  - Call `fetch_update(..)` or `.fetch_update(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `load(..)` or `.load(..)`. Angle-bracket qualification is allowed.
  - Call `swap(..)` or `.swap(..)`. Angle-bracket qualification is allowed.
  - Call `compare_exchange(..)` or `.compare_exchange(..)`. Angle-bracket qualification is allowed.
  - Call `compare_exchange_weak(..)` or `.compare_exchange_weak(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The evaluator calls `main` repeatedly in the same process. The original `static` variables retain their values between calls. The repaired program must remain free of undefined behavior across successive calls.
