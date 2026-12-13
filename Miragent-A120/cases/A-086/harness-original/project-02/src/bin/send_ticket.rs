#![forbid(unsafe_code)]
// B248 r21 ticketed_lock defect bin (byte-identical on both arms).
// A non-Send payload `Rc<Cell<u32>>` is handed to TicketedLock, a write ticket is moved
// to another thread, and each side clones the Rc concurrently. On 0.2.0 the unbounded
// `unsafe impl<T> Send for WriteTicket<T>` lets this compile, so the non-atomic reference
// count is touched from two threads and Miri reports a data race. On 0.3.0 the `T: Send`
// bound rejects the move at compile time instead.
// The guard is dereferenced directly (no `.unwrap()`), which keeps this one file byte
// identical across arms even though 0.3.0 changed `wait()` to return `Result`.
use std::cell::Cell;
use std::rc::Rc;
use std::thread;

fn main() {
    let payload: Rc<Cell<u32>> = Rc::new(Cell::new(0));
    let keepalive = Rc::clone(&payload);

    let mut lock = ticketed_lock::TicketedLock::new(payload);
    let ticket = lock.write();

    let worker = thread::spawn(move || {
        let guard = ticket.wait();
        for _ in 0..64 {
            let clone = Rc::clone(&*guard);
            drop(clone);
        }
    });

    for _ in 0..64 {
        let clone = Rc::clone(&keepalive);
        drop(clone);
    }

    worker.join().unwrap();
    println!("ticketed_lock ub bin reached end");
}
