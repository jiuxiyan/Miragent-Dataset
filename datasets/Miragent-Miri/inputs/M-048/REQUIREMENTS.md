# M-048 · Task requirements

Edit only `src/main.rs`.

## Required interfaces

Preserve the following interfaces and their original signatures.

- `firstn` — `fn firstn() -> impl Coroutine<Yield = u64, Return = ()>`
  Crate root

- `CoroutineIteratorAdapter` — `struct CoroutineIteratorAdapter<G>(G);`
  Crate root

- `Iterator::next` — `impl<G> Iterator for CoroutineIteratorAdapter<G> where G: Coroutine<Return = ()> { type Item = G::Yield; fn next(&mut self) -> Option<Self::Item> }`
  Iterator implementation for `CoroutineIteratorAdapter<G>` at the crate root

## Required operations

The repaired `main` must still perform each core operation below.

- Call `next(..)` or `.next(..)`. Angle-bracket qualification is allowed.

## Evaluation

The evaluator runs the repaired program under every official configuration with a fixed Miri toolchain and checks semantic consistency using hidden tests.
The repaired `main` must return normally. A panic or abort fails even if Miri reports no undefined behavior.
Preserve the original functionality. Removing the undefined behavior report alone is insufficient. Do not empty `main` or bypass a core operation.
