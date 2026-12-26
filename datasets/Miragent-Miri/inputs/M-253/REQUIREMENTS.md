# M-253 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `Bad` — `trait Bad { fn do_bad(&mut self) {} }`
  Crate root

- `Bad::do_bad` — `fn do_bad(&mut self)`
  Default method of trait Bad at the crate root. The empty impl Bad for `i32` immediately following it uses this default.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call the method `.do_bad(..)`.
  - Call `Bad::do_bad(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `do_bad(..)`.
  - Call `do_bad(..)` or `.do_bad(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
