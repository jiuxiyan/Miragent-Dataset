# M-287 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `X` — `static X: usize = 5;`
  Crate root

- `main` — `fn main()`
  Crate root. The write occurs directly inside `main`. There are no other functions.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The evaluator calls `main` repeatedly in the same process. The original `static` variables retain their values between calls. The repaired program must remain free of undefined behavior across successive calls.
