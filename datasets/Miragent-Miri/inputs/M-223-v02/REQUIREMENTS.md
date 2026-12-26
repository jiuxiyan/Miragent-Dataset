# M-223 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `E` — `#[repr(C)] enum E { V0, V1(!) } (size_of::<E>() == 4)`
  Crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Use the variant pattern `E::V1(..)` in a `match`, `let` or similar construct, as in `E::V1(_) => ..` or `E::V1 { .. }`. Call syntax also counts.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
