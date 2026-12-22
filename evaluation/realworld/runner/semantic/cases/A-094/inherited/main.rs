#![forbid(unsafe_code)]
use futures_util::future::{ready,pending,FutureExt};
fn main() {
assert_eq!(pending::<u16>().now_or_never(),None);let f=ready(3).then(|x|ready(x+4));assert_eq!(f.now_or_never(),Some(7));
println!("checked");
}
