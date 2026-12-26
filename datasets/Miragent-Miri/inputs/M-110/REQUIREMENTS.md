# M-110 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `myfun` — `fn myfun(ptr: *mut i32) -> i32`
  Private top-level function after `main` at the crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `myfun(..)` or `.myfun(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call the method `.as_ref(..)`.

You may perform these operations indirectly through `myfun`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
