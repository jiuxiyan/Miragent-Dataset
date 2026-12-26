# M-406 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `static_uninit_atomic` — `fn static_uninit_atomic() -> &'static AtomicUsize`
  Crate root

- `relaxed` — `fn relaxed()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `relaxed(..)` or `.relaxed(..)`. Angle-bracket qualification is allowed.
- Call `static_uninit_atomic(..)` or `.static_uninit_atomic(..)`. Angle-bracket qualification is allowed.
- Call `spawn(..)` or `.spawn(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call the method `.store(..)`.
  - Call `AtomicUsize::store(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `store(..)`.
- Perform at least one of the following operations.
  - Call the method `.load(..)`.
  - Call `AtomicUsize::load(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `load(..)`.

You may perform these operations indirectly through `relaxed`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The repaired program must leave no heap allocations unreleased. The hidden checks report leaks at process exit. Replace intentional leaks in the original, such as uses of `Box::leak` or `mem::forget`, with code that releases the allocation.
