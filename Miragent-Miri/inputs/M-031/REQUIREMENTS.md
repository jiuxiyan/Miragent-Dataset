# M-031 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `Newtype` — `struct Newtype<'a>(#[allow(dead_code)] &'a mut i32, #[allow(dead_code)] i32)`
  Crate root

- `dealloc_while_running` — `fn dealloc_while_running(_n: Newtype<'_>, dealloc: impl FnOnce())`
  Crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `dealloc_while_running(..)` or `.dealloc_while_running(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Dereference a pointer or reference with `*p`.
  - Call the method `.as_mut(..)`.
- Perform at least one of the following operations.
  - Call `from_raw(..)` or `.from_raw(..)`. Angle-bracket qualification is allowed.
  - Call `dealloc(..)` or `.dealloc(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The repaired program must leave no heap allocations unreleased. The hidden checks report leaks at process exit. Replace intentional leaks in the original, such as uses of `Box::leak` or `mem::forget`, with code that releases the allocation.
