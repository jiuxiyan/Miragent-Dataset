# M-177 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call the method `.offset(..)`.
  - Call `offset(..)` or `.offset(..)`. Angle-bracket qualification is allowed.
  - Call the method `.wrapping_offset(..)`.
  - Call `wrapping_offset(..)` or `.wrapping_offset(..)`. Angle-bracket qualification is allowed.
  - Call the method `.add(..)`.
  - Call `add(..)` or `.add(..)`. Angle-bracket qualification is allowed.
  - Call the method `.wrapping_add(..)`.
  - Call `wrapping_add(..)` or `.wrapping_add(..)`. Angle-bracket qualification is allowed.
  - Call the method `.byte_add(..)`.
  - Call `byte_add(..)` or `.byte_add(..)`. Angle-bracket qualification is allowed.
  - Call the method `.wrapping_byte_add(..)`.
  - Call `wrapping_byte_add(..)` or `.wrapping_byte_add(..)`. Angle-bracket qualification is allowed.
  - Call the method `.wrapping_byte_sub(..)`.
  - Call `wrapping_byte_sub(..)` or `.wrapping_byte_sub(..)`. Angle-bracket qualification is allowed.
  - Use the infix operator `+`. Compound assignment also counts.
  - Use the infix operator `-`. Compound assignment also counts.
  - Call the method `.addr(..)`.
  - Use a cast `x as T` where the type starts with `usize`, as in `f as usize`. An alias such as `use a::b as c` does not count.
  - Call the method `.expose_provenance(..)`.
  - Use a cast `x as T` where the type starts with `isize`, as in `f as isize`. An alias such as `use a::b as c` does not count.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The repaired program must leave no heap allocations unreleased. The hidden checks report leaks at process exit. Replace intentional leaks in the original, such as uses of `Box::leak` or `mem::forget`, with code that releases the allocation.
