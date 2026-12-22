# M-382 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `MyUninit` — `union MyUninit { init: (), uninit: [char; 1] }`
  Top-level union before `main` at the crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Use the variant pattern `MyUninit(..)` in a `match`, `let` or similar construct, as in `MyUninit(_) => ..` or `MyUninit { .. }`. Call syntax also counts.
  - Call `std::mem::zeroed(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `zeroed(..)`.
  - Call `mem::zeroed(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `zeroed(..)`.
  - Call `zeroed(..)` or `.zeroed(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
