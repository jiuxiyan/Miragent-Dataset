


use std::mem;
use std::thread::{sleep, spawn};
use std::time::Duration;

#[derive(Copy, Clone)]
struct EvilSend<T>(pub T);

unsafe impl<T> Send for EvilSend<T> {}
unsafe impl<T> Sync for EvilSend<T> {}

fn main() {
    let mut a = 0u32;
    let data_ptr = &mut a as *mut u32;
    let c = EvilSend(data_ptr);

    let join = unsafe {
        spawn(move || {
            let c = c;
            *c.0 = 32;
        })
    };


    mem::drop(join);
    sleep(Duration::from_millis(200));





    spawn(|| ()).join().unwrap();

    let join2 = unsafe {
        spawn(move || {
            let c = c;
            *c.0 = 64;
        })
    };

    join2.join().unwrap();
}
