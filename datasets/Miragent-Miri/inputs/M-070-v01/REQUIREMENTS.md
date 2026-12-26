# M-070 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The thread body is a closure inside `main`, with no top-level function of its own.

## Required operations

The repaired `main` must still perform each core operation below.

- Call `spawn(..)` or `.spawn(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `store(..)` or `.store(..)`. Angle-bracket qualification is allowed.
  - Call `swap(..)` or `.swap(..)`. Angle-bracket qualification is allowed.
  - Call `compare_exchange(..)` or `.compare_exchange(..)`. Angle-bracket qualification is allowed.
  - Call `compare_exchange_weak(..)` or `.compare_exchange_weak(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `load(..)` or `.load(..)`. Angle-bracket qualification is allowed.
  - Call `swap(..)` or `.swap(..)`. Angle-bracket qualification is allowed.
  - Call `compare_exchange(..)` or `.compare_exchange(..)`. Angle-bracket qualification is allowed.
  - Call `compare_exchange_weak(..)` or `.compare_exchange_weak(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Dereference a pointer or reference with `*p`.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The repaired program must leave no heap allocations unreleased. The hidden checks report leaks at process exit. Replace intentional leaks in the original, such as uses of `Box::leak` or `mem::forget`, with code that releases the allocation.
