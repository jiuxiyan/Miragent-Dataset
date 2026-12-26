use std::cell::UnsafeCell;

fn main() {
    fn nested_cell() -> UnsafeCell<UnsafeCell<i32>> { UnsafeCell::new(UnsafeCell::new(0)) }
    unsafe {
        let c = &nested_cell();
        let inner_uniq = &mut *c.get();


        let inner_shr = &*inner_uniq;


        *c.get() = UnsafeCell::new(1);


        let _val = *inner_shr.get();
    }
}
