#![forbid(unsafe_code)]
use crossbeam_queue::SegQueue;

fn main() {
    // T = Box<u32>: an owning pointer must be non-null, so a zeroed slot is an invalid value.
    let q: SegQueue<Box<u32>> = SegQueue::new();
    q.push(Box::new(7u32));
    let got = q.pop().expect("item");
    assert_eq!(*got, 7);
    println!("crossbeam-queue zeroed owning slot clean: {}", *got);
}
