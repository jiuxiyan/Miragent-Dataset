#![forbid(unsafe_code)]
use atom::AtomSetOnce;
use std::cell::Cell;
use std::rc::Rc;
use std::thread;

fn main() {
    let payload = Rc::new(Cell::new(5u32));
    let once: AtomSetOnce<Box<Rc<Cell<u32>>>> =
        AtomSetOnce::new(Box::new(Rc::clone(&payload)));
    // dup() clones the stored P out of a shared &self while main still owns a clone.
    thread::scope(|s| {
        let o = &once;
        s.spawn(move || {
            if let Some(b) = o.dup() {
                let rc = *b;
                rc.set(8);
            }
        });
        payload.set(6);
    });
    println!("atom shared dup reached end");
}
