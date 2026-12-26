# M-309 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `main` — `fn main()`
  Crate root

- `retagx_retagy_retx_writey_rety` — `fn retagx_retagy_retx_writey_rety()`
  Crate root. Both thread bodies are closures inside this function. The nested function `as_mut` is declared inside a closure.

## Required operations

The repaired `main` must still perform each core operation below.

- Call `retagx_retagy_retx_writey_rety(..)` or `.retagx_retagy_retx_writey_rety(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Call `spawn(..)` or `.spawn(..)`. Angle-bracket qualification is allowed.
  - Call `spawn_scoped(..)` or `.spawn_scoped(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `std::ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.

You may perform these operations indirectly through `retagx_retagy_retx_writey_rety`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
