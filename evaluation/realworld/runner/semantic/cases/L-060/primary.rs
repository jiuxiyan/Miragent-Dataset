#![forbid(unsafe_code)]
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

fn main() {
    use capnp::{any_pointer, message::Builder, text_list};
    let mut msg = Builder::new_default();
    {
        let root: any_pointer::Builder = msg.init_root();
        let mut names: text_list::Builder = root.initn_as(3);
        names.set(0, "sand");
        names.set(1, "dune");
        names.set(2, "reef");
    }
    let mut other = Builder::new_default();
    other
        .set_root(msg.get_root_as_reader::<text_list::Reader>().unwrap())
        .unwrap();
    drop(msg);
    let got = other.get_root_as_reader::<text_list::Reader>().unwrap();
    observe!(
        1,
        (got.len(), got.get(0).unwrap(), got.get(2).unwrap()),
        (3, "sand", "reef"),
        (2, "sand", "dune")
    );
}
