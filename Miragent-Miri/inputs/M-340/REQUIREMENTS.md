# M-340 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. The code obtains aliasing pointers, writes and calls add inside `main`.

- `Foo` — `struct Foo(u64)`
  Tuple struct at the crate root. Field 0 has type `u64` and the constructor is Foo(u64).

- `Foo::add` — `fn add(&mut self, n: u64) -> u64`
  Crate root, in the impl Foo block

## Required operations

The repaired `main` must still perform each core operation below.

- Call `add(..)` or `.add(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `std::ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
