# M-087 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `convert` — `fn convert(a: &AtomicU16) -> &[AtomicU8; 2]`
  Private top-level function at the crate root. Its return value is a8 in `main`.

## Required operations

The repaired `main` must still perform each core operation below.

- Call `convert(..)` or `.convert(..)`. Angle-bracket qualification is allowed.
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

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
