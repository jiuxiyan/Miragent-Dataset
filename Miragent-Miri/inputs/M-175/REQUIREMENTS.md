# M-175 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The program has no other functions, types or impls.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `byte_offset_from(..)` or `.byte_offset_from(..)`. Angle-bracket qualification is allowed.
  - Call `byte_offset_from_unsigned(..)` or `.byte_offset_from_unsigned(..)`. Angle-bracket qualification is allowed.
  - Call `offset_from(..)` or `.offset_from(..)`. Angle-bracket qualification is allowed.
  - Call `offset_from_unsigned(..)` or `.offset_from_unsigned(..)`. Angle-bracket qualification is allowed.
  - Call `ptr_offset_from(..)` or `.ptr_offset_from(..)`. Angle-bracket qualification is allowed.
  - Call `ptr_offset_from_unsigned(..)` or `.ptr_offset_from_unsigned(..)`. Angle-bracket qualification is allowed.
  - Call `addr(..)` or `.addr(..)`. Angle-bracket qualification is allowed.
  - Use a cast `x as T` where the type starts with `usize`, as in `f as usize`. An alias such as `use a::b as c` does not count.
  - Use a cast `x as T` where the type starts with `isize`, as in `f as isize`. An alias such as `use a::b as c` does not count.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
