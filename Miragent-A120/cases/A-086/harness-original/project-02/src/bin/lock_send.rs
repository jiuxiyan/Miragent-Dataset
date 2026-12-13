#![forbid(unsafe_code)]
// B248 r21 ticketed_lock second defect bin (byte-identical on both arms).
// Same root cause as the ticket bin -- an `unsafe impl` written without a `T: Send` bound --
// but a different reachable manifestation: this one never moves a ticket. It moves the
// TicketedLock ITSELF across a thread boundary (0.2.0 :158 `unsafe impl<T> Send for
// TicketedLock<T>`), then calls `unlock()` in the worker. `unlock` hands back the payload,
// so the worker ends up owning an `Rc<Cell<u32>>` whose clone is still live on the main
// thread: two threads then mutate the same `Cell` with no synchronization, which Miri
// reports as a data race on the vulnerable arm. On 0.3.0 `unsafe impl<T: Send + Sync> Send`
// (:145) rejects the move at compile time (E0277 for both Send and Sync), and nothing runs.
//
// The channel handshake only orders `unlock` against the start of the loops; it places NO
// ordering between the two mutation loops, which is exactly the safe-code race the missing
// bound permits. thread::yield_now() lets the two loops interleave under Miri's scheduler.
use std::cell::Cell;
use std::rc::Rc;
use std::sync::mpsc;
use std::thread;

fn main() {
    let payload: Rc<Cell<u32>> = Rc::new(Cell::new(0));
    let keepalive = Rc::clone(&payload);

    let (ready_tx, ready_rx) = mpsc::channel::<()>();

    let lock = ticketed_lock::TicketedLock::new(payload);
    let worker = thread::spawn(move || {
        // requires TicketedLock<Rc<Cell<u32>>>: Send, which 0.2.0 grants unconditionally
        let mine = lock.unlock();
        ready_tx.send(()).unwrap();
        for _ in 0..64 {
            thread::yield_now();
            mine.set(mine.get().wrapping_add(1));
        }
    });

    ready_rx.recv().unwrap();
    for _ in 0..64 {
        thread::yield_now();
        keepalive.set(keepalive.get().wrapping_add(1));
    }

    worker.join().unwrap();
    println!("ticketed_lock lock-send bin reached end");
}
