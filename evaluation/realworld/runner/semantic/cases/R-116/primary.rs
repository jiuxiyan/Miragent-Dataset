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
    use crypto2::streamcipher::Chacha20;
    let cipher = Chacha20::new(&[41u8; 32]);
    let nonce = [7u8; 12];
    let mut data = b"non-secret memory test data".repeat(3);
    let plain = data.clone();
    cipher.encrypt_slice(2, &nonce, &mut data);
    let changed = plain != data;
    cipher.decrypt_slice(2, &nonce, &mut data);
    let short = plain[..plain.len() - 1].to_vec();
    observe!(1, (changed, data), (true, plain), (true, short));
}
