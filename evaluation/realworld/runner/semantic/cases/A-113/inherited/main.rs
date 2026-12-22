#![forbid(unsafe_code)]
use std::future::{ready,Future};use std::task::{Context,Poll,Waker};use std::pin::Pin;use unicycle::FuturesUnordered;
fn main() {
let mut q=FuturesUnordered::new();let mut c=Context::from_waker(Waker::noop());for n in [7,2,5]{q.push(ready(n));}let mut seen=vec![];for _ in 0..3{if let Poll::Ready(Some(x))=Pin::new(&mut q.next()).poll(&mut c){seen.push(x);}}seen.sort();assert_eq!(seen,[2,5,7]);assert_eq!(q.len(),0);
println!("checked");
}
