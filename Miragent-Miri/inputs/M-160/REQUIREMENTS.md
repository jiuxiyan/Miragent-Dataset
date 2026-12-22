# M-160 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::intrinsics::float_to_int_unchecked(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `float_to_int_unchecked(..)`.
  - Call `float_to_int_unchecked(..)` or `.float_to_int_unchecked(..)`. Angle-bracket qualification is allowed.
  - Call `f64::to_int_unchecked(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `to_int_unchecked(..)`.
  - Call the method `.to_int_unchecked(..)`.
  - Use a cast `x as T` where the type starts with `u128`, as in `f as u128`. An alias such as `use a::b as c` does not count.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
