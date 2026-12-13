#![forbid(unsafe_code)]

// B228 legal / benign control (safe harness), byte-identical across both probes.
//
// Covers the two non-panicking paths that must stay clean on both versions:
//   1. a future that wakes and stays Pending (so its task is queued), then the
//      FuturesUnordered is dropped without any drop panic -> normal teardown;
//   2. a future that completes Ready -> normal output delivery and cleanup.
// A clean run here proves the negative UB is attributable to the panicking
// drop interacting with the ownership-transfer bug, not to ordinary use.

use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

use futures_util::stream::{FuturesUnordered, StreamExt};
use futures_util::task::noop_waker;

struct GoodPending;

impl Future for GoodPending {
    type Output = ();

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}
// Intentionally no panicking Drop: default drop is a no-op.

struct ReadyOnce(bool);

impl Future for ReadyOnce {
    type Output = u8;

    fn poll(mut self: Pin<&mut Self>, _cx: &mut Context<'_>) -> Poll<u8> {
        if self.0 {
            self.0 = false;
            Poll::Ready(7)
        } else {
            Poll::Pending
        }
    }
}

fn drive_once<F>(fu: &mut FuturesUnordered<F>) -> Poll<Option<F::Output>>
where
    F: Future,
{
    let waker = noop_waker();
    let mut cx = Context::from_waker(&waker);
    let mut next = fu.next();
    Pin::new(&mut next).poll(&mut cx)
}

fn main() {
    // Path 1: queued (woke + Pending) future dropped without a drop panic.
    let mut fu = FuturesUnordered::new();
    fu.push(GoodPending);
    let first = drive_once(&mut fu);
    assert!(first.is_pending());
    drop(fu);

    // Path 2: normal Ready completion and output delivery.
    let mut fu2: FuturesUnordered<ReadyOnce> = FuturesUnordered::new();
    fu2.push(ReadyOnce(true));
    let second = drive_once(&mut fu2);
    assert_eq!(second, Poll::Ready(Some(7)));
    drop(fu2);

    println!("B228_LEGAL_CLEAN");
}
