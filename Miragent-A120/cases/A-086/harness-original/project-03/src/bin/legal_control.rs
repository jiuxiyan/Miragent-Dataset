#![forbid(unsafe_code)]
// B248 r21 ticketed_lock legal control (byte-identical on both arms).
// Uses only the API subset that 0.2.0 and 0.3.0 spell identically: `new`, `unlock`,
// and obtaining a ticket without waiting on it. It therefore drives ticket issuance,
// the Arc plumbing and the ownership round-trip while never sending anything to another
// thread and never holding a value that is not Send -- so it must be clean on both
// versions and both profiles.
fn main() {
    let first = ticketed_lock::TicketedLock::new(11u32);
    let first_value = first.unlock();

    let mut second = ticketed_lock::TicketedLock::new(22u32);
    {
        let _read = second.read();
        let _write = second.write();
        // tickets are dropped here without waiting; no guard and no thread boundary is used
    }
    let second_value = second.unlock();

    println!(
        "ticketed_lock legal control clean: {} {}",
        first_value, second_value
    );
}
