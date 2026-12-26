
#![feature(coroutines, coroutine_trait, stmt_expr_attributes)]

use std::ops::{Coroutine, CoroutineState};
use std::pin::Pin;

fn firstn() -> impl Coroutine<Yield = u64, Return = ()> {
    #[coroutine]
    static move || {
        let mut num = 0;
        let num = &mut num;
        *num += 0;

        yield *num;
        *num += 1;
    }
}

struct CoroutineIteratorAdapter<G>(G);

impl<G> Iterator for CoroutineIteratorAdapter<G>
where
    G: Coroutine<Return = ()>,
{
    type Item = G::Yield;

    fn next(&mut self) -> Option<Self::Item> {
        let me = unsafe { Pin::new_unchecked(&mut self.0) };
        match me.resume(()) {
            CoroutineState::Yielded(x) => Some(x),
            CoroutineState::Complete(_) => None,
        }
    }
}

fn main() {
    let mut coroutine_iterator_2 = {
        let initial_contents = CoroutineIteratorAdapter(firstn());
        let mut primary_iterator = Box::new(initial_contents);
        primary_iterator.next();

        Box::new(*primary_iterator)
    };

    coroutine_iterator_2.next();
}
