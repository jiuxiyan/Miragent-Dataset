# M-247 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. All operations occur inside `main`.

- `Data` — `#[repr(C, packed)] struct Data { pad: u8, ptr: &'static i32 }`
  Private struct at the crate root, lines 4–8 of the original after comment removal

- `Wrapper` — `struct Wrapper { align: u64, data: Data }`
  Private struct at the crate root, lines 11–14 of the original after comment removal

- `G` — `static G: i32 = 0;`
  Private `static` at the crate root, line 16 of the original after comment removal

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `read_unaligned(..)` or `.read_unaligned(..)`. Angle-bracket qualification is allowed.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The evaluator calls `main` repeatedly in the same process. The original `static` variables retain their values between calls. The repaired program must remain free of undefined behavior across successive calls.
