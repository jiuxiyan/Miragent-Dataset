#![forbid(unsafe_code)]
// B220 benign control: identical rendering bridge, no panic, so with_prefix pushes and
// then normally pops the name before the backing String drops. Must be clean on BOTH ends.
use rocket_http::uri::{Formatter, Query, UriDisplay};

struct LegalValue;

impl UriDisplay<Query> for LegalValue {
    fn fmt(&self, f: &mut Formatter<'_, Query>) -> std::fmt::Result {
        f.write_raw("v")
    }
}

struct LegalDisplay;

impl UriDisplay<Query> for LegalDisplay {
    fn fmt(&self, f: &mut Formatter<'_, Query>) -> std::fmt::Result {
        let name = String::from("key");
        f.write_named_value(&name, LegalValue)
    }
}

fn main() {
    let s = format!("{}", &LegalDisplay as &dyn UriDisplay<Query>);
    assert_eq!(s, "key=v");
    println!("B220_LEGAL_CLEAN output={:?}", s);
}
