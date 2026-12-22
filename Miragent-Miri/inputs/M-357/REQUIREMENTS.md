# M-357 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `Foo` — `struct Foo { val16: u16, val32: u32 } (#[repr(C)], deriving Debug, Copy, Clone, size_of::<Foo>() == 8)`
  Crate root

- `Bar` — `struct Bar { bytes: [u8; 8] } (#[repr(C)], deriving Debug, Copy, Clone, size_of::<Bar>() == 8)`
  Crate root

- `FooBar` — `union FooBar { foo: Foo, bar: Bar } (#[repr(C)], size_of::<FooBar>() == 8)`
  Crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Read a value through a pointer with `*p`, as in `let v = *p;`. A write such as `*p = v` or a borrow such as `&*p` does not count.
  - Call `read(..)` or `.read(..)`. Angle-bracket qualification is allowed.
  - Call `read_unaligned(..)` or `.read_unaligned(..)`. Angle-bracket qualification is allowed.
  - Call the method `.as_ref(..)`.
  - Use `foobar` by name to read its value or take its address, as in `let x = &foobar;`, `assert_eq!(foobar, ..)`, `addr_of!(foobar)` or a function argument. A declaration alone does not count.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
