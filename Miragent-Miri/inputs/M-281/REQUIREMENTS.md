# M-281 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `X` — `static X: usize = 5;`
  Crate root

- `main` — `fn main()`
  Crate root. All statements are inside `main`. There are no other functions.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Use `X` by name to read its value or take its address, as in `let x = &X;`, `assert_eq!(X, ..)`, `addr_of!(X)` or a function argument. A declaration alone does not count.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The evaluator calls `main` repeatedly in the same process. The original `static` variables retain their values between calls. The repaired program must remain free of undefined behavior across successive calls.
