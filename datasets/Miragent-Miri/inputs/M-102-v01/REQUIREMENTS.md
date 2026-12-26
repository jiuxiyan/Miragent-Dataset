# M-102 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `Foo` — `trait Foo: PartialEq<i32> + std::fmt::Debug + Send + Sync`
  Crate root

- `Foo::a` — `fn a(&self) -> i32 { 10 }`
  Default method of trait Foo at the crate root, declared with `#[allow(dead_code)]`

- `Foo::z` — `fn z(&self) -> i32 { 11 }`
  Default method of trait Foo at the crate root, declared with `#[allow(dead_code)]`

- `Foo::y` — `fn y(&self) -> i32 { 12 }`
  Default method of trait Foo at the crate root, declared with `#[allow(dead_code)]`

- `Bar` — `trait Bar: Foo`
  Crate root

- `Bar::b` — `fn b(&self) -> i32 { 20 }`
  Default method of trait Bar at the crate root, declared with `#[allow(dead_code)]`

- `Bar::w` — `fn w(&self) -> i32 { 21 }`
  Default method of trait Bar at the crate root, declared with `#[allow(dead_code)]`

- `Baz` — `trait Baz: Bar`
  Crate root

- `Baz::c` — `fn c(&self) -> i32 { 30 }`
  Default method of trait Baz at the crate root, declared with `#[allow(dead_code)]`

- `<i32 as Foo>::a` — `fn a(&self) -> i32 { 100 }`
  impl Foo for `i32` at the crate root

- `<i32 as Bar>::b` — `fn b(&self) -> i32 { 200 }`
  impl Bar for `i32` at the crate root

- `<i32 as Baz>::c` — `fn c(&self) -> i32 { 300 }`
  impl Baz for `i32` at the crate root

- `main` — `fn main()`
  Crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Perform at least one of the following operations.
  - Call `a(..)` or `.a(..)`. Angle-bracket qualification is allowed.
  - Call `z(..)` or `.z(..)`. Angle-bracket qualification is allowed.
  - Call `y(..)` or `.y(..)`. Angle-bracket qualification is allowed.
  - Call `eq(..)` or `.eq(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
