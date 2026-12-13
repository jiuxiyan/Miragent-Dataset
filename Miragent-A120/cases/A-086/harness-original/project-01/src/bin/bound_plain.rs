#![forbid(unsafe_code)]
// B248 r21 derived bin #2 (NOT part of the 12-cell matrix).
// Purpose: isolate the unbounded `unsafe impl<T> Send` itself, with no other mechanism.
// The ticket carries T = Rc<Cell<u32>>, which is not Send and which the program never
// shares: the payload is moved (not shared) into the ticket, so this program has no data
// race and no other UB to reach. The only thing that decides the outcome is whether
// `WriteTicket<Rc<Cell<u32>>>: Send` holds.
//   0.2.0 -> the unbounded impl (:115) makes the closure satisfy `F: Send`, so the
//            program COMPILES and RUNS (rc0) while a non-Send payload crosses a thread
//            boundary. That is the soundness hole demonstrated without any UB.
//   0.3.0 -> `unsafe impl<T: Send> Send for WriteTicket<T>` (:111) leaves `F: Send`
//            unsatisfied, so thread::spawn is rejected with E0277 and nothing executes.
// Note this bin never calls wait(), so the 0.3.0 `Result` signature change cannot mask
// the bound -- unlike the byte-identical defect bin, which stops at E0614 instead.
use std::cell::Cell;
use std::rc::Rc;
use std::thread;

fn main() {
    let payload: Rc<Cell<u32>> = Rc::new(Cell::new(0));
    let mut lock = ticketed_lock::TicketedLock::new(payload);
    let ticket = lock.write();

    let worker = thread::spawn(move || {
        // `ticket` is WriteTicket<Rc<Cell<u32>>>; this move is what requires it to be Send.
        drop(ticket);
    });

    worker.join().unwrap();
    println!("ticketed_lock bound-plain bin: non-Send payload crossed a thread boundary");
}
