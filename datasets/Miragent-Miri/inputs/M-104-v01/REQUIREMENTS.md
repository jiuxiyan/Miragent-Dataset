# M-104 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `Foo` — `enum Foo { Var1, Var2(bool), Var3 }`
  Crate root, with `#[derive(Copy, Clone, PartialEq)]`

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `std::mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `transmute(..)` or `.transmute(..)`. Angle-bracket qualification is allowed.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call the method `.read(..)`.
  - Call `ptr::read(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `read(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
