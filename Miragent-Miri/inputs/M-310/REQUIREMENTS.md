# M-310 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `inner` — `fn inner(x: &mut i32, f: fn(*mut i32))`
  Crate root, before `main`

## Required operations

The repaired `main` must still perform each core operation below.

- Call `inner(..)` or `.inner(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `f(..)` or `.f(..)`. Angle-bracket qualification is allowed.

You may perform these operations indirectly through `inner`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The repaired program must leave no heap allocations unreleased. The hidden checks report leaks at process exit. Replace intentional leaks in the original, such as uses of `Box::leak` or `mem::forget`, with code that releases the allocation.
