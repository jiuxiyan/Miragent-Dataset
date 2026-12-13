#![forbid(unsafe_code)]
// B220 negative differential harness (all safe; the unsafe transmute is production code).
// Mirrors upstream rocket 0.4.7 src/uri/formatter.rs::prefix_soundness_test, but the
// private `prefixes` assert is omitted (it is unreachable externally and, on the vulnerable
// 0.4.6, would panic-during-unwind and mask the use-after-free we are measuring).
use rocket_http::uri::{Formatter, Query, UriDisplay};
use std::panic::{catch_unwind, AssertUnwindSafe};

struct MyValue;

impl UriDisplay<Query> for MyValue {
    fn fmt(&self, _f: &mut Formatter<'_, Query>) -> std::fmt::Result {
        panic!("b220-trigger")
    }
}

struct MyDisplay;

impl UriDisplay<Query> for MyDisplay {
    fn fmt(&self, formatter: &mut Formatter<'_, Query>) -> std::fmt::Result {
        struct Wrapper<'a, 'b>(&'a mut Formatter<'b, Query>);

        impl<'a, 'b> Drop for Wrapper<'a, 'b> {
            fn drop(&mut self) {
                let _overlap = String::from("12345");
                let _ = self.0.write_raw("world");
            }
        }

        let wrapper = Wrapper(formatter);
        let temporary_string = String::from("hello");

        // write_named_value pushes a transmutated &'static str pointing at
        // temporary_string, then MyValue panics. On 0.4.6 the manual pop() is skipped,
        // so the dangling prefix survives; after temporary_string drops, Wrapper's
        // write_raw reads through the freed allocation. On 0.4.7 PrefixGuard::drop pops
        // during unwind, so the prefix stack is empty and the read is sound.
        let _ = catch_unwind(AssertUnwindSafe(|| {
            wrapper.0.write_named_value(&temporary_string, MyValue)
        }));

        Ok(())
    }
}

fn main() {
    let s = format!("{}", &MyDisplay as &dyn UriDisplay<Query>);
    println!("B220_NEGATIVE_DONE output={:?}", s);
}
