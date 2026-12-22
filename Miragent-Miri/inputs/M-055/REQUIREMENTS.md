# M-055 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `via_ref` — `fn via_ref(x: *const (i32, i32)) -> *const i32`
  Crate root

- `direct_raw` — `fn direct_raw(x: *const (i32, i32)) -> *const i32`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `via_ref(..)` or `.via_ref(..)`. Angle-bracket qualification is allowed.
- Call `direct_raw(..)` or `.direct_raw(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Dereference a pointer or reference with `*p`.
  - Cast to a raw pointer with `x as *const T` or `x as *mut T`. An alias such as `use a::b as c` does not count.
  - Call the method `.cast(..)`.

You may perform these operations indirectly through `via_ref`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
