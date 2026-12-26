# M-217 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `Empty` — `trait Empty {}`
  Crate root

- `FunnyPointer` — `#[repr(transparent)] pub struct FunnyPointer(dyn Empty);`
  Crate root

- `FunnyPointer::from_data_ptr` — `pub unsafe fn from_data_ptr(data: &String, ptr: *const Meta) -> &Self`
  Inherent impl for FunnyPointer at the crate root

- `Meta` — `#[repr(C)] pub struct Meta { drop_fn: fn(&mut ()), size: usize, align: usize }`
  Crate root

- `Meta::new` — `fn new() -> Self`
  Inherent impl for Meta at the crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `FunnyPointer::from_data_ptr(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `from_data_ptr(..)`.
  - Call `from_data_ptr(..)` or `.from_data_ptr(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
