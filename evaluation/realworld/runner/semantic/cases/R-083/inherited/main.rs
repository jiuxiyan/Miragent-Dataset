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
use thin_vec::ThinVec;
fn main() {
    let done=Rc::new(Cell::new(0));
    let moved;
    {
        let mut data=ThinVec::with_capacity(8);
        for value in [11,13,17,19] { data.push(Item::new(value,&done)); }
        data.insert(2,Item::new(16,&done));
        moved=data.remove(1);
        assert_eq!(moved.n,13);
        assert_eq!(data.as_slice().iter().map(|v|v.n).collect::<Vec<_>>(),[11,16,17,19]);
        assert_eq!(done.get(),0);
    }
    assert_eq!(done.get(),4);
    drop(moved);
    assert_eq!(done.get(),5);
    println!("ok");
}
