#![forbid(unsafe_code)]
use crossbeam_queue::SegQueue;

static VALUE: u32 = 7;

fn main() {
    // T = &'static u32: a reference must be non-null, so a zeroed slot is an invalid value.
    let q: SegQueue<&'static u32> = SegQueue::new();
    q.push(&VALUE);
    let got = q.pop().expect("item");
    assert_eq!(*got, 7);
    println!("crossbeam-queue zeroed reference slot clean: {}", *got);
}
