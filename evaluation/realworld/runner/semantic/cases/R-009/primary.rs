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
    use csv_sniffer::Sniffer;
    let mut sample = String::from("city;number;score\n");
    for i in 1..=25 {
        sample.push_str(&format!("coast;{};{}.5\n", i, i * 2));
    }
    let meta = Sniffer::new()
        .sniff_reader(std::io::Cursor::new(sample.as_bytes()))
        .unwrap();
    observe!(
        1,
        (meta.num_fields, meta.dialect.delimiter),
        (3, b';'),
        (2, b';')
    );
}
