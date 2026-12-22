# M-364 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `byte_with_provenance` — `fn byte_with_provenance<T>(val: u8, prov: *const T, frag_idx: usize) -> MaybeUninit<u8>`
  Top-level generic function before `main` at the crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `alloc_zeroed(..)` or `.alloc_zeroed(..)`. Angle-bracket qualification is allowed.
  - Call `alloc(..)` or `.alloc(..)`. Angle-bracket qualification is allowed.
  - Call `allocate(..)` or `.allocate(..)`. Angle-bracket qualification is allowed.
  - Call `GlobalAlloc::alloc(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `alloc(..)`.
  - Call `into_raw(..)` or `.into_raw(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Write through a pointer with `*p = v`. Compound assignments such as `*p += v` also count.
  - Call the method `.write(..)`.
  - Call `std::ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `ptr::write(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `write(..)`.
  - Call `write(..)` or `.write(..)`. Angle-bracket qualification is allowed.
  - Call `write_unaligned(..)` or `.write_unaligned(..)`. Angle-bracket qualification is allowed.
- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call `read_unaligned(..)` or `.read_unaligned(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.
  - Call the method `.cmp(..)`.
  - Call `Ord::cmp(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `cmp(..)`.
- Perform at least one of the following operations.
  - Call `dealloc(..)` or `.dealloc(..)`. Angle-bracket qualification is allowed.
  - Call `deallocate(..)` or `.deallocate(..)`. Angle-bracket qualification is allowed.
  - Call `GlobalAlloc::dealloc(..)`. Angle-bracket qualification is allowed. After importing this path with `use`, you may also call `dealloc(..)`.
  - Call `from_raw(..)` or `.from_raw(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
