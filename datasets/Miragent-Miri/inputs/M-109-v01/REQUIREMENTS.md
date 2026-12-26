# M-109 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `S` — `pub struct S(i32);`
  Crate root, before `main`

- `change_arg` — `#[expect(unused_variables, unused_assignments)] fn change_arg(mut x: S, ptr: *mut S)`
  Private top-level function after `main` at the crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `change_arg(..)` or `.change_arg(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

You may perform these operations indirectly through `change_arg`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
