# M-103 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `set_discriminant` — `fn set_discriminant(ptr: &mut Option<NonZero<i32>>)`
  Crate root, with `#[custom_mir(dialect = "runtime", phase = "optimized")]`

- `Option` — `enum Option<T> { None, Some(T) }`
  Crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `set_discriminant(..)` or `.set_discriminant(..)`. Angle-bracket qualification is allowed.
- Call `SetDiscriminant(..)` or `.SetDiscriminant(..)`. Angle-bracket qualification is allowed.

You may perform these operations indirectly through `set_discriminant`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
