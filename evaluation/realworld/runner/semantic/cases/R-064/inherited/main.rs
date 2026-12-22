#![forbid(unsafe_code)]
use std::rc::Rc;
use std::cell::Cell;

struct Item { n: usize, done: Rc<Cell<usize>> }
impl Item {
    fn new(n: usize, done: &Rc<Cell<usize>>) -> Self {
        Item{ n, done: Rc::clone(done) }
    }
}
impl Drop for Item {
    fn drop(&mut self) {
        self.done.set(self.done.get()+1);
    }
}
use circular_buffer::FixedCircularBuffer;
fn main() {
    let done=Rc::new(Cell::new(0));
    let moved;
    {
        let mut q=FixedCircularBuffer::<Item,16>::new();
        for n in [1,2,3,4] {
            assert!(q.push_front(Item::new(n,&done)).is_none());
        }
        q.front_mut().expect("nonempty").n+=5;
        moved=q.pop_back().expect("nonempty");
        assert_eq!(moved.n,1);
        assert_eq!(q.iter().map(|it|it.n).collect::<Vec<_>>(),[9,3,2]);
        assert_eq!(done.get(),0);
    }
    assert_eq!(done.get(),3);
    assert_eq!(moved.n,1);
    drop(moved);
    assert_eq!(done.get(),4);
    println!("ok");
}
