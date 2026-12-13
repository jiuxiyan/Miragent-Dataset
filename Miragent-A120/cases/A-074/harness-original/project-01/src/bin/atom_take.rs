#![forbid(unsafe_code)]
use atom::Atom;
use std::cell::Cell;
use std::rc::Rc;
use std::thread;

fn main() {
    let payload = Rc::new(Cell::new(7u32));
    let atom: Atom<Box<Rc<Cell<u32>>>> = Atom::new(Box::new(Rc::clone(&payload)));
    // 0.3.5 grants Atom<P>: Send/Sync with no P: Send bound, so the atom itself crosses.
    thread::scope(|s| {
        let moved = &atom;
        s.spawn(move || {
            let taken = moved.take();
            if let Some(b) = taken {
                let rc = *b;
                rc.set(9);
                drop(rc);
            }
        });
        payload.set(11);
        let _ = atom.swap(Box::new(Rc::clone(&payload)));
    });
    println!("atom cross-thread take reached end {}", payload.get());
}
