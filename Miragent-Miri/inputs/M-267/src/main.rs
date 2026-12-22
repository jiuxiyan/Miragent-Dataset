use std::cell::UnsafeCell;

fn main() {
    unsafe {
        let c = &UnsafeCell::new(UnsafeCell::new(0));
        let inner_uniq = &mut *c.get();


        let inner_shr = &*inner_uniq;


        *c.get() = UnsafeCell::new(1);


        let _val = *inner_shr.get();
    }
}
