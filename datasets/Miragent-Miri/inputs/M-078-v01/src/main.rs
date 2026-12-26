


use std::mem;
use std::thread::{sleep, spawn};
use std::time::Duration;

#[derive(Copy, Clone)]
struct EvilSend<T>(pub T);

unsafe impl<T> Send for EvilSend<T> {}
unsafe impl<T> Sync for EvilSend<T> {}

fn main() {
    let mut a;
    a = 0u32;
    let b = &mut a as *mut u32;
    let c = EvilSend(b);

    let join = unsafe {
        spawn(move || {
            let c = c;
            *c.0 = 32;
        })
    };


    mem::drop(join);
    sleep(Duration::from_millis(200));





    spawn(|| ()).join().unwrap();

    let second_join = unsafe {
        spawn(move || {
            let c = c;
            *c.0 = 64;
        })
    };

    second_join.join().unwrap();
}
