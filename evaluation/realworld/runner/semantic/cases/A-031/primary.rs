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
    use cryptoki::{
        mechanism::MechanismType,
        object::{Attribute, AttributeType},
    };
    let item = Attribute::AllowedMechanisms(vec![MechanismType::AES_CBC, MechanismType::AES_ECB]);
    let copy = item.clone();
    let ty = copy.attribute_type() == AttributeType::AllowedMechanisms;
    let (a, n) = if let Attribute::AllowedMechanisms(list) = copy {
        (list[0] == MechanismType::AES_CBC, list.len())
    } else {
        (false, 0)
    };
    observe!(1, (ty, a, n), (true, true, 2), (true, false, 1));
}
