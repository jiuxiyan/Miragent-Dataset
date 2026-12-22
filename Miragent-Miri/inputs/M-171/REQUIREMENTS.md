# M-171 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `deref_meta` — `pub unsafe fn deref_meta(p: *const *const i32) -> ()`
  Crate root. The body uses custom MIR via the mir! macro.

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `deref_meta(..)` or `.deref_meta(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `PtrMetadata(..)` or `.PtrMetadata(..)`. Angle-bracket qualification is allowed.
  - Call `ptr_metadata(..)` or `.ptr_metadata(..)`. Angle-bracket qualification is allowed.
  - Call `std::ptr::metadata(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `metadata(..)`.
  - Call `metadata(..)` or `.metadata(..)`. Angle-bracket qualification is allowed.
  - Call the method `.to_raw_parts(..)`.

You may perform these operations indirectly through `deref_meta`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
