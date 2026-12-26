
use std::cell::UnsafeCell;








pub fn main() {


    let initial_contents = [32, 33];
    let mut x: UnsafeCell<[u32; 2]> = UnsafeCell::new(initial_contents);
    let first_ref = &mut x;
    let cell_ptr = first_ref.get() as *mut u32;

    let int = first_ref as *mut UnsafeCell<[u32; 2]> as usize;
    let wild = int as *mut UnsafeCell<u32>;

    let ref2 = unsafe { &mut *cell_ptr };


    let ref3 = unsafe { &mut *wild.wrapping_add(1) };

    let protect = |arg4: &mut u32| {

        *arg4 = 41;


        let ref5 = &mut *arg4;
        let _int = ref5 as *mut u32 as usize;


        let ref6 = unsafe { &mut *ref3.get() };




























        return (ref6 as *mut u32).wrapping_sub(1);









    };

    let ptr = protect(ref2);

    let _fail = unsafe { *ptr };
}
