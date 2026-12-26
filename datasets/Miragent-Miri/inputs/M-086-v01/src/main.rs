
use std::sync::atomic::Ordering::*;
use std::sync::atomic::*;

static P: AtomicPtr<u8> = AtomicPtr::new(core::ptr::null_mut());

fn main() {
    let first_thread = std::thread::spawn(|| {
        while P.load(Relaxed).is_null() {
            std::hint::spin_loop();
        }
        unsafe {

            let ptr = P.load(Relaxed);
            *ptr = 127;

        }
    });




    let mut val: u8;
    val = 0;






    P.store(std::ptr::addr_of_mut!(val), Relaxed);


    first_thread.join().unwrap();


    assert_eq!(val, 127);
}
