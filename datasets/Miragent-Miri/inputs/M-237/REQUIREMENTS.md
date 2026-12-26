# M-237 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The functions `ptr_bytes` and `zero_with_provenance` are nested inside `main`. The constant `PTR_SIZE` is at the crate root.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call the method `.addr(..)`.
  - Use a cast `x as T` where the type starts with `usize`, as in `f as usize`. An alias such as `use a::b as c` does not count.
  - Call the method `.expose_provenance(..)`.
- Perform at least one of the following operations.
  - Call `with_addr(..)` or `.with_addr(..)`. Angle-bracket qualification is allowed.
  - Call `with_exposed_provenance(..)` or `.with_exposed_provenance(..)`. Angle-bracket qualification is allowed.
  - Call `with_exposed_provenance_mut(..)` or `.with_exposed_provenance_mut(..)`. Angle-bracket qualification is allowed.
  - Call `map_addr(..)` or `.map_addr(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
