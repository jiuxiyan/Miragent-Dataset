#![forbid(unsafe_code)]
// B248 r21 derived bin (single arm per version, excluded from the 8-cell matrix).
// Purpose: expose the `T: Send` bound itself, independent of the E0614 signature clash
// that stops the byte-identical defect bin on 0.3.0. On 0.3.0 the moving closure captures
// `WriteTicket<Rc<Cell<u32>>>`, so requiring `T: Send` fails with E0277. On 0.2.0 `wait()`
// returns the guard directly, so `.unwrap()` does not exist and the bin fails with E0599.
use std::cell::Cell;
use std::rc::Rc;
use std::thread;

fn main() {
    let payload: Rc<Cell<u32>> = Rc::new(Cell::new(0));
    let mut lock = ticketed_lock::TicketedLock::new(payload);
    let ticket = lock.write();

    let worker = thread::spawn(move || {
        let guard = ticket.wait().unwrap();
        let seen = Rc::strong_count(&*guard);
        println!("bound bin worker sees rc={}", seen);
    });

    worker.join().unwrap();
}
