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
    use iced_x86::{Code, Instruction, Mnemonic};
    let mut a = Instruction::default();
    a.set_code(Code::Nopd);
    a.set_len(1);
    let mut b = a;
    b.set_len(2);
    observe!(
        1,
        (
            a.mnemonic() == Mnemonic::Nop,
            a.len(),
            b.len(),
            b.code() == a.code()
        ),
        (true, 1, 2, true),
        (false, 1, 1, true)
    );
}
