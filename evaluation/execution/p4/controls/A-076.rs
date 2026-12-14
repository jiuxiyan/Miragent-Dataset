#![forbid(unsafe_code)]
use conqueue::Queue;

fn main() {
    // One producer and one consumer, used sequentially by the same thread.
    let (sender, mut receiver) = Queue::unbounded();
    let mut received = Vec::new();
    assert_eq!(receiver.pop(), None);
    sender.push(12u32);
    sender.push(33);
    received.push(receiver.pop().expect("first"));
    sender.push(45);
    received.push(receiver.pop().expect("second"));
    received.push(receiver.pop().expect("third"));
    assert_eq!(receiver.pop(), None);
    sender.push(28);
    received.push(receiver.pop().expect("after refill"));
    assert_eq!(received, [12, 33, 45, 28]);
    assert_eq!(receiver.pop(), None);
    println!("delivered={}", received.len());
}
