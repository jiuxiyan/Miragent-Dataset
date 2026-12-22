# M-366 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `MyAlloc` — `struct MyAlloc(usize, usize)`
  Tuple struct at the crate root with `#[allow(unused)]` and two `usize` fields

- `MyAlloc::allocate` — `fn allocate(&self, _layout: Layout) -> Result<NonNull<[u8]>, std::alloc::AllocError>`
  Associated method in `unsafe` `impl std::alloc::Allocator` for MyAlloc at the crate root. The original method body is unimplemented!().

- `MyAlloc::deallocate` — `unsafe fn deallocate(&self, _ptr: NonNull<u8>, _layout: Layout)`
  Associated method in `unsafe` `impl std::alloc::Allocator` for MyAlloc at the crate root. The original method body is unimplemented!().

- `MyBox` — `struct MyBox<T> { ptr: NonNull<T>, alloc: MyAlloc }`
  Crate root, with `#[repr(C)]`

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `std::mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `core::mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `mem::transmute(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `transmute(..)`.
  - Call `transmute(..)` or `.transmute(..)`. Angle-bracket qualification is allowed.
  - Call `Box::from_raw_in(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `from_raw_in(..)`.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
