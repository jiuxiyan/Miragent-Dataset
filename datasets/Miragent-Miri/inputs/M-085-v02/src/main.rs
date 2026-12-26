
use std::sync::atomic::Ordering::*;
use std::sync::atomic::*;

static P: AtomicPtr<u8> = AtomicPtr::new(core::ptr::null_mut());

fn main() {

    let mut val: u8 = 0;

    let t1 = std::thread::spawn(|| {
        while P.load(Relaxed).is_null() {
            std::hint::spin_loop();
        }
        unsafe {

            let ptr = P.load(Relaxed);
            *ptr = 127;

        }
    });


    let _val = val;






    P.store(std::ptr::addr_of_mut!(val), Relaxed);


    let t1_completion = t1.join();
    t1_completion.unwrap();


    assert_eq!(val, 127);
}
