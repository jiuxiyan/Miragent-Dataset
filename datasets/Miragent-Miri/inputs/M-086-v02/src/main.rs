
use std::sync::atomic::Ordering::*;
use std::sync::atomic::*;

static P: AtomicPtr<u8> = AtomicPtr::new(core::ptr::null_mut());

fn main() {
    let t1 = std::thread::spawn(|| {
        loop {
            if !P.load(Relaxed).is_null() { break; }
            std::hint::spin_loop();
        }
        unsafe {

            let ptr = P.load(Relaxed);
            *ptr = 127;

        }
    });




    let mut val: u8 = 0;






    P.store(std::ptr::addr_of_mut!(val), Relaxed);


    t1.join().unwrap();


    assert_eq!(val, 127);
}
