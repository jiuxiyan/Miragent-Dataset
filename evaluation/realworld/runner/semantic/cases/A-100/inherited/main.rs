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
use once_cell::unsync::OnceCell;
fn main() {
    let done=Rc::new(Cell::new(0));
    let calls=Cell::new(0);
    let retained;
    {
        let slot=OnceCell::<Item>::new();
        for n in [5,8,3] {
            let val=slot.get_or_init(|| {
                calls.set(calls.get()+1);
                Item::new(n,&done)
            });
            assert_eq!(val.n,5);
        }
        assert_eq!(calls.get(),1);
        retained=slot.into_inner().expect("stored");
    }
    assert_eq!(retained.n,5);
    assert_eq!(done.get(),0);
    drop(retained);
    assert_eq!(done.get(),1);
    println!("ok");
}
