# M-374 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `Trait` — `trait Trait<U> { fn foo(&self) where U: HigherRanked { } }`
  Crate root, immediately followed by the blanket implementation `impl<T, U>` `Trait<U>` for T {}

- `Trait::foo` — `fn foo(&self) where U: HigherRanked`
  Default method of `trait Trait<U>`, with an empty body

- `HigherRanked` — `trait HigherRanked {}`
  Crate root, immediately followed by impl HigherRanked for `for<'a>` fn(&'a ()) {}

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `core::mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `transmute(..)` or `.transmute(..)`. Angle-bracket qualification is allowed.
  - Cast to a raw pointer with `x as *const T` or `x as *mut T`. An alias such as `use a::b as c` does not count.
- Perform at least one of the following operations.
  - Call the method `.foo(..)`.
  - Call `Trait::foo(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `foo(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
