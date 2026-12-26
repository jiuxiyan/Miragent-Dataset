# M-068 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `LEAK` — `static mut LEAK: usize = 0`
  Crate root

- `fill` — `fn fill(v: &mut i32)`
  Crate root

- `evil` — `fn evil()`
  Crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `fill(..)` or `.fill(..)`. Angle-bracket qualification is allowed.
- Call `evil(..)` or `.evil(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Dereference a pointer or reference with `*p`.
  - Call the method `.as_mut(..)`.
  - Call the method `.as_ref(..)`.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Use a cast `x as T` where the type starts with `usize`, as in `f as usize`. An alias such as `use a::b as c` does not count.
  - Call the method `.expose_provenance(..)`.

You may perform these operations indirectly through `fill`, `evil`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The evaluator calls `main` repeatedly in the same process. The original `static` variables retain their values between calls. The repaired program must remain free of undefined behavior across successive calls.
