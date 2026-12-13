#![forbid(unsafe_code)]

// B228 MRG-CRATES-FUTURESUTIL-0002 negative trigger (safe harness).
//
// On futures-util 0.3.30, dropping a FuturesUnordered while a task is still
// linked in the ready-to-run queue and whose future panics on drop makes
// release_task skip `mem::forget(task)` during unwind. The task Arc is then
// released while the ready queue still holds its raw pointer; when the queue
// is dropped it runs Arc::from_raw on the freed pointer => use-after-free.
//
// 0.3.31 transfers Arc ownership via ManuallyDrop before dropping the future
// and leaks the queue on unwind, so the same safe program panics but performs
// no invalid memory access. All unsafe code lives inside futures-util itself.

use std::future::Future;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::pin::Pin;
use std::task::{Context, Poll};

use futures_util::stream::{FuturesUnordered, StreamExt};
use futures_util::task::noop_waker;

struct Bomb;

impl Future for Bomb {
    type Output = ();

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        // Schedule the task: FuturesUnordered enqueues the task raw pointer and
        // sets queued=true without taking an extra Arc reference count.
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}

impl Drop for Bomb {
    fn drop(&mut self) {
        panic!("B228 bomb: future drop panics while task is queued");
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
    let outcome = catch_unwind(AssertUnwindSafe(|| {
        let mut fu = FuturesUnordered::new();
        fu.push(Bomb);
        let first = drive_once(&mut fu);
        // The bomb future returned Pending after waking, so its task is now
        // parked in the ready-to-run queue with queued=true.
        assert!(first.is_pending());
        // Dropping the set here invokes release_task on the queued bomb.
    }));

    // The drop panic is expected and caught on both versions; the difference
    // is memory safety: 0.3.30 reaches a freed task pointer during unwind while
    // 0.3.31 keeps the allocation alive (and leaks the queue by design).
    println!("B228_NEGATIVE_panic_caught={}", outcome.is_err());
}
