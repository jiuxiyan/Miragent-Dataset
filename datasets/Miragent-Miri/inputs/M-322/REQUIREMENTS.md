# M-322 · Task requirements

Edit only `src/nested/nested/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root, line 6 of the original after comment removal. There are no other locally defined functions, types or impls.

- `utils::run_provenance_gc` — `#[path = "../../../utils/mod.rs"] mod utils; (called as utils::run_provenance_gc();)`
  Module utils at the crate root, lines 3–4 of the original after comment removal. The function is defined in the read-only upstream helper utils/mod.rs.

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `utils::run_provenance_gc(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `run_provenance_gc(..)`.
  - Call `miri_run_provenance_gc(..)` or `.miri_run_provenance_gc(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Dereference a pointer or reference with `*p`.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call `read_unaligned(..)` or `.read_unaligned(..)`. Angle-bracket qualification is allowed.
  - Call `as_ref(..)` or `.as_ref(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
