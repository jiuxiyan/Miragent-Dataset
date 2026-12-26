# M-397 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `MySlice` — `struct MySlice { prefix: u64, tail: [u8] }`
  Crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `core::mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `transmute(..)` or `.transmute(..)`. Angle-bracket qualification is allowed.
  - Call `std::ptr::from_raw_parts(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `from_raw_parts(..)`.
  - Call `ptr::from_raw_parts(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `from_raw_parts(..)`.
  - Call `from_raw_parts(..)` or `.from_raw_parts(..)`. Angle-bracket qualification is allowed.
  - Call `std::ptr::from_raw_parts_mut(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `from_raw_parts_mut(..)`.
  - Call `ptr::from_raw_parts_mut(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `from_raw_parts_mut(..)`.
  - Call `from_raw_parts_mut(..)` or `.from_raw_parts_mut(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The repaired program must leave no heap allocations unreleased. The hidden checks report leaks at process exit. Replace intentional leaks in the original, such as uses of `Box::leak` or `mem::forget`, with code that releases the allocation.
