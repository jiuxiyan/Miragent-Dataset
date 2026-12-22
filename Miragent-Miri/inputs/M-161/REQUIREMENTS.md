# M-161 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The core operation is a single call in an `unsafe` block inside `main`. There are no other top-level functions, types or `static` items.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::intrinsics::float_to_int_unchecked(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `float_to_int_unchecked(..)`.
  - Call `float_to_int_unchecked(..)` or `.float_to_int_unchecked(..)`. Angle-bracket qualification is allowed.
  - Call `f64::to_int_unchecked(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `to_int_unchecked(..)`.
  - Call the method `.to_int_unchecked(..)`.
  - Call `to_int_unchecked(..)` or `.to_int_unchecked(..)`. Angle-bracket qualification is allowed.
  - Use a cast such as `f as u32` or `p as *const u8`. An alias such as `use a::b as c` does not count.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
