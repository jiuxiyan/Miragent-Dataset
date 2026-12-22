# M-113 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `S` — `#[repr(C)] struct S(i32, [u8; 128]);`
  Crate root

- `docall` — `fn docall(out: &mut S)`
  Crate root

- `startpanic` — `fn startpanic() -> ()`
  Crate root

- `callee` — `fn callee() -> S`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `docall(..)` or `.docall(..)`. Angle-bracket qualification is allowed.
- Call `callee(..)` or `.callee(..)`. Angle-bracket qualification is allowed.

You may perform these operations indirectly through `docall`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
