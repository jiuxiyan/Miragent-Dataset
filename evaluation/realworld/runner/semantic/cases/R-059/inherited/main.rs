#![forbid(unsafe_code)]
use tokio::sync::mpsc;
fn main() {
let (tx,mut rx)=mpsc::channel(1);tx.try_send(3).unwrap();assert!(tx.try_send(8).is_err());assert_eq!(rx.try_recv(),Ok(3));tx.try_send(9).unwrap();drop(tx);assert_eq!(rx.try_recv(),Ok(9));assert_eq!(rx.try_recv(),Err(mpsc::error::TryRecvError::Disconnected));
println!("checked");
}
