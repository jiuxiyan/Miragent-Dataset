#![forbid(unsafe_code)]
use circular_buffer::FixedCircularBuffer;
use std::rc::Rc;

fn main() {
    let tag = Rc::new(());
    {
        let mut q = FixedCircularBuffer::<(u32, Rc<()>), 8>::new();
        for value in [21, 34, 55] {
            assert!(q.push_back((value, tag.clone())).is_none());
        }
        assert_eq!(q.len(), 3);
        assert_eq!(q.front().map(|v| v.0), Some(21));
        assert_eq!(q.back().map(|v| v.0), Some(55));
        assert_eq!(Rc::strong_count(&tag), 4);
        let first = q.pop_front().expect("nonempty queue");
        assert_eq!(first.0, 21);
        drop(first);
        assert_eq!(q.iter().map(|v| v.0).collect::<Vec<_>>(), [34, 55]);
        assert_eq!(Rc::strong_count(&tag), 3);
    }
    assert_eq!(Rc::strong_count(&tag), 1);
    println!("order=21,34,55 remaining=2 owners=1");
}
