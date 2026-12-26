# M-100 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `T1::method1` — `fn method1(self: Box<Self>);`
  Trait T1 at the crate root. The original declaration has `#[allow(dead_code)]`.

- `T2::method2` — `fn method2(self: Box<Self>);`
  Trait T2 at the crate root

- `<i32 as T1>::method1` — `fn method1(self: Box<Self>) {}`
  impl T1 for `i32` at the crate root, with an empty function body

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `method2(..)` or `.method2(..)`. Angle-bracket qualification is allowed.
  - Call `method1(..)` or `.method1(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
