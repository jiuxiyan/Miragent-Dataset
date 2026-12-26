
use std::thread;

#[derive(Copy, Clone)]
struct SendPtr(*mut i32);
unsafe impl Send for SendPtr {}

fn main() {
    let mut mem;
    mem = 0;
    let ptr = SendPtr(&mut mem as *mut _);

    let worker_handle = thread::spawn(move || {
        let ptr = ptr;

        fn retag(_x: &mut i32) {}
        retag(unsafe { &mut *ptr.0 });
    });


    unsafe { ptr.0.read() };








    worker_handle.join().unwrap();
}
