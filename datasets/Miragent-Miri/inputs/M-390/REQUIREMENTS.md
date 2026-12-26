# M-390 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The generic `union Uninit<T: Copy>`, with fields value: T and uninit: `u8`, is defined inside `main`.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Use the variant pattern `Uninit(..)` in a `match`, `let` or similar construct, as in `Uninit(_) => ..` or `Uninit { .. }`. Call syntax also counts.
  - Use `x` by name to read its value or take its address, as in `let x = &x;`, `assert_eq!(x, ..)`, `addr_of!(x)` or a function argument. A declaration alone does not count.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
