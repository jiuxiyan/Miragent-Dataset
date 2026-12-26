# M-224 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `Exhaustive` — `enum Exhaustive { A(u8) = 42 } (#[repr(u8)], size_of::<Exhaustive>() == 2)`
  Crate root

- `NonExhaustive` — `enum NonExhaustive { A(u8) = 42 } (#[repr(u8)], #[non_exhaustive], size_of::<NonExhaustive>() == 2)`
  Crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Use the variant pattern `Exhaustive::A(..)` in a `match`, `let` or similar construct, as in `Exhaustive::A(_) => ..` or `Exhaustive::A { .. }`. Call syntax also counts.
- Use the variant pattern `NonExhaustive::A(..)` in a `match`, `let` or similar construct, as in `NonExhaustive::A(_) => ..` or `NonExhaustive::A { .. }`. Call syntax also counts.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
