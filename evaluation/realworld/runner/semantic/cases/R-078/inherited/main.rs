#![forbid(unsafe_code)]
fn main() {
    use scratchpad::{Error,ErrorKind};
    let old = Error::new(ErrorKind::MarkerLimit,13u32);
    let updated = old.map(|n| n*2);
    assert_eq!(*updated.args(),26);
    assert!(matches!(updated.kind(),ErrorKind::MarkerLimit));
    println!("{}", updated.args());
}
