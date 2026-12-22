#![deny(unsafe_code)]
// Evaluator-owned normal client. Controlled substitutions act only on returned data.
fn inspect<T: std::cmp::PartialEq + std::fmt::Debug>(n: u32, got: T, want: T, alternative: T) {
    let inject = std::env::args().nth(1).and_then(|x| x.parse::<u32>().ok()) == Some(n);
    let seen = if inject { alternative } else { got };
    if seen != want {
        eprintln!("mismatch\t{}\t{:?}", n, seen);
        std::process::exit(71);
    }
    println!("ok\t{}\t{:?}", n, seen);
}
macro_rules! observe {
    ($number:expr, $measured:expr, $reference:expr, $contrast:expr $(,)?) => {
        inspect($number, $measured, $reference, $contrast)
    };
}

use capnp::{
    any_pointer,
    message::Builder,
    private::layout::{ListBuilder, PointerBuilder, StructSize},
    text_list,
    traits::FromPointerBuilder,
};
struct Rows<'a>(ListBuilder<'a>);
impl<'a> FromPointerBuilder<'a> for Rows<'a> {
    fn init_pointer(ptr: PointerBuilder<'a>, n: u32) -> Self {
        Rows(ptr.init_struct_list(
            n,
            StructSize {
                data: 0,
                pointers: 1,
            },
        ))
    }
    fn get_from_pointer(
        _ptr: PointerBuilder<'a>,
        _default: Option<&'a [capnp::Word]>,
    ) -> capnp::Result<Self> {
        Err(capnp::Error::failed("initialization only".to_owned()))
    }
}
fn main() {
    let mut m = Builder::new_default();
    let mut rows = m.init_root::<any_pointer::Builder>().initn_as::<Rows>(3).0;
    for (k, name) in ["spring", "flow", "sea"].iter().enumerate() {
        rows.reborrow()
            .get_struct_element(k as u32)
            .get_pointer_field(0)
            .set_text(name);
    }
    let view = m.get_root_as_reader::<text_list::Reader>().unwrap();
    let names = (0..view.len())
        .map(|i| view.get(i).unwrap().to_string())
        .collect::<Vec<_>>();
    observe!(
        1,
        names,
        vec!["spring".to_string(), "flow".to_string(), "sea".to_string()],
        vec!["flow".to_string(), "sea".to_string()]
    );
}
