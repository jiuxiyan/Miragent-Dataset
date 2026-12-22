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
use stable_vec::InlineStableVec;
fn main(){
    let done=Rc::new(Cell::new(0));
    let detached;
    {
        let mut slots=InlineStableVec::with_capacity(8);
        for n in [17,9,23,8] { slots.push(Item::new(n,&done)); }
        detached=slots.remove(1).expect("present");
        assert_eq!(detached.n,9);
        assert_eq!(slots.get(2).expect("present").n,23);
        slots.get_mut(3).expect("present").n+=1;
        assert!(slots.insert(1,Item::new(18,&done)).is_none());
        assert_eq!(slots.iter().map(|(k,v)|(k,v.n)).collect::<Vec<_>>(),[(0,17),(1,18),(2,23),(3,9)]);
        assert_eq!(done.get(),0);
    }
    assert_eq!(done.get(),4);
    drop(detached);
    assert_eq!(done.get(),5);
    println!("ok");
}
