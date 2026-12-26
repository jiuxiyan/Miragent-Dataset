# M-015 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `demo_box_advanced_unique` — `fn demo_box_advanced_unique(mut our: Box<i32>) -> i32`
  Private top-level function before `main` at the crate root

- `LEAK` — `static mut LEAK: *mut i32`
  Top-level `static` at the crate root, after use `std::ptr`;

- `unknown_code_2` — `fn unknown_code_2()`
  Private top-level function at the crate root, after `unknown_code_1`

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `demo_box_advanced_unique(..)` or `.demo_box_advanced_unique(..)`. Angle-bracket qualification is allowed.
- Call `unknown_code_2(..)` or `.unknown_code_2(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `std::ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

You may perform these operations indirectly through `demo_box_advanced_unique`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The evaluator calls `main` repeatedly in the same process. The original `static` variables retain their values between calls. The repaired program must remain free of undefined behavior across successive calls.
