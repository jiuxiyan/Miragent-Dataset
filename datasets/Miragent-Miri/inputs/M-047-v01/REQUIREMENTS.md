# M-047 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root. Inside `main`, a local `static` X starts at AlignedI64(0). The code performs an atomic load.

- `AlignedI64` — `#[repr(align(8))] struct AlignedI64(#[allow(dead_code)] i64)`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `AtomicI64::load(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `load(..)`.
  - Call the method `.load(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.

The evaluator calls `main` repeatedly in the same process. The original `static` variables retain their values between calls. The repaired program must remain free of undefined behavior across successive calls.
